import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException,Depends
from pydantic import BaseModel,EmailStr
from enum import Enum
from requests import session
from sqlmodel import SQLModel,Field,Session,create_engine,select
from pwdlib import PasswordHash
import jwt
from datetime import datetime,timedelta,timezone
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer

load_dotenv()

SECRET_KEY=os.getenv("SECRET_KEY")
schema = OAuth2PasswordBearer(tokenUrl="connexion") # lis le jeton dans l'en tete et dis a fastapi ou se connecte 


def hasher_mot_de_passe(mot_de_passe):
    hacheur=PasswordHash.recommended() #  Choisit l'algorithme recommande Argon2
    empreinte=hacheur.hash(mot_de_passe)
    return empreinte

def verifier_mot_de_passe(mot_de_passe,empreinte):
    hacheur=PasswordHash.recommended() 
    return hacheur.verify(mot_de_passe,empreinte)

def utilisateur_courant(jeton: str=Depends(schema)):
    try:
        contenu=jwt.decode(jeton,SECRET_KEY, algorithms=["HS256"]) #verifie la signature et l'expiration
    except (jwt.PyJWTError):
        raise HTTPException(status_code=401, detail="Jeton invalide ou expire")
    with Session(engine) as session:
        utilisateur=session.get(Utilisateur, contenu["sub"])
        if utilisateur is None:
            raise HTTPException(status_code=401, detail="Compte Introuvable")
        return utilisateur

def commercant_requis(utilisateur : Utilisateur = Depends(utilisateur_courant)):
    if utilisateur.role != RoleUtilisateur.Commercant:
        raise HTTPException(status_code=403, detail="Reserve aux commercants")
    return utilisateur

def client_requis(utilisateur : Utilisateur = Depends(utilisateur_courant)):
    if utilisateur.role != RoleUtilisateur.Client:
        raise HTTPException(status_code=403, detail="Reserve aux clients")
    return utilisateur

def livreur_requis(utilisateur: Utilisateur=Depends(utilisateur_courant)):
    if utilisateur.role != RoleUtilisateur.Livreur:
        raise HTTPException(status_code=403, detail="Reserve aux Livreurs")
    return utilisateur

app=FastAPI()

class StatutCommande(str, Enum):
    en_attente="en_attente"
    pret="pret"
    livre="livre"

class Commande(SQLModel, table=True):
    id : int | None =Field(default=None, primary_key=True)
    client_id : int=Field(foreign_key="utilisateur.id")
    quantite : int
    prix_unitaire : float
    statut : StatutCommande=StatutCommande.en_attente
    produit_id: int =Field(foreign_key="produit.id")

class CommandeCreation(SQLModel):
    produit_id : int
    quantite : int =Field(gt=0)

class Produit(SQLModel, table=True):
    id : int | None=Field(default=None, primary_key=True)
    article : str
    prix : float
    stock : int
    actif : bool = True

class ProduitCreation(SQLModel):
    article : str
    prix : float = Field(gt=0)
    stock : int =Field(ge=0)
    actif :bool = True

class RoleUtilisateur(str, Enum):
    Commercant = "commercant"
    Livreur = "livreur"
    Client = "client"

class Utilisateur(SQLModel, table=True):
    id : int | None=Field(default=None, primary_key=True)
    nom : str
    email : EmailStr = Field(unique=True, index=True) #index pour eviter que ca aille fouiller toute la base mais saute et tombe directement sur la bonne ligne 
    mot_de_passe_hash : str
    role : RoleUtilisateur = RoleUtilisateur.Client

class UtilisateurCreation(SQLModel):
    nom : str
    email : EmailStr = Field(unique=True)
    mot_de_passe : str = Field(min_length=8, max_length=256)

class UtilisateurPublic(SQLModel):
    nom : str
    email : EmailStr
    role : RoleUtilisateur

class DemandeConnexion(SQLModel):
    email: EmailStr
    mot_de_passe: str

class CommandesResponse(SQLModel):
    quantite : int
    prix_unitaire : float
    statut : StatutCommande
    produit_id : int

class ProduitsResponsePublic(SQLModel):
    article : str
    prix : float
 
engine=create_engine(os.getenv("DATABASE_URL")) # connexion du code avec la base de donnee
SQLModel.metadata.create_all(engine) # creation des tables declarees avec table=True

@app.get("/commandes", response_model= list[CommandesResponse])
def lister_commander(utilisateur : Utilisateur = Depends(utilisateur_courant)):
    with Session(engine) as session: # ouvre une conversation avec la base de donnee
        requete=select(Commande)
        if (utilisateur.role != RoleUtilisateur.Commercant and utilisateur.role != RoleUtilisateur.Livreur ):
            requete=select(Commande).where(Commande.client_id == utilisateur.id) #donne moi toutes les lignes de cette table correspondants a l'utilisateur connecte
        if (utilisateur.role != RoleUtilisateur.Commercant and utilisateur.role != RoleUtilisateur.Client):
            requete = select(Commande).where(Commande.statut == "pret")
        resultat=session.exec(requete).all() # execute la requete
    return resultat

@app.get("/commandes/{commande_id}", response_model=CommandesResponse)
def afficher_une_commande(commande_id: int, utilisateur: Utilisateur = Depends(utilisateur_courant)):
        with Session(engine) as session:
            resultat = session.get(Commande, commande_id)
            if resultat is None or (utilisateur.role == RoleUtilisateur.Client and resultat.client_id != utilisateur.id):
                raise HTTPException (status_code=404, detail="Commande Introuvable")
            if (utilisateur.role != RoleUtilisateur.Commercant and utilisateur.role != RoleUtilisateur.Client):
                if resultat.statut == "en_attente":
                    raise HTTPException (status_code=404, detail= "Commande introuvable")
        return resultat

@app.get("/produits")
def lister_produits(utilisateur : Utilisateur=Depends(utilisateur_courant)):
    model = Produit
    with Session(engine) as session:
        requete=select(Produit)
        if utilisateur.role != RoleUtilisateur.Commercant:
            requete=select(Produit).where(Produit.actif==True)
            model = ProduitsResponsePublic
        produits=session.exec(requete).all()
        return (model.model_validate(produit) for produit in produits) 

@app.get("/produits/{produit_id}")
def afficher_un_produit(produit_id : int, utilisateur : Utilisateur = Depends(utilisateur_courant) ):
    with Session(engine) as session:
        produit=session.get(Produit, produit_id)
        if produit is None:
            raise HTTPException(status_code=404, detail="Produit Introuvable")
        if utilisateur.role != RoleUtilisateur.Commercant:
            if not produit.actif:
                raise HTTPException(status_code=404, detail="Produit Introuvable")
            return ProduitsResponsePublic.model_validate(produit)
        return produit

@app.post("/commandes", status_code=201)
def creer_commande(commande : CommandeCreation, utilisateur : Utilisateur = Depends(client_requis)):
    with Session(engine) as session:
        produit=session.get(Produit,commande.produit_id)
        if produit is None:
            raise HTTPException(status_code=404, detail="Produit Introuvable")
        if not produit.actif:
            raise HTTPException(status_code=409, detail="Produit Indisponible a la commande")
        if(commande.quantite>produit.stock):
            raise HTTPException(status_code=409, detail=f"Stock limitee a {produit.stock} articles")
        nouvelle_commande=Commande(produit_id=produit.id , quantite=commande.quantite , prix_unitaire=produit.prix,client_id=utilisateur.id )
        session.add(nouvelle_commande)
        produit.stock-=nouvelle_commande.quantite
        session.commit()
        session.refresh(nouvelle_commande) #pour charger la commande et recuperer son id
        return nouvelle_commande

@app.post("/produits", dependencies=[Depends(commercant_requis)], status_code=201)
def ajouter_produits(produit_in : ProduitCreation):
    produit=Produit.model_validate(produit_in)
    with Session(engine) as session:
        session.add(produit)
        session.commit()
        session.refresh(produit)
    return produit

@app.patch("/commandes/{commande_id}/statut", dependencies=[Depends(commercant_requis)])
def modifier_statut(commande_id : int, statut: StatutCommande):
    with Session(engine) as session:
        commande=session.get(Commande, commande_id)
        if commande is None:
            raise HTTPException(status_code=404, detail="Commande introuvable")
        commande.statut=statut
        session.commit()
        session.refresh(commande)
    return commande

@app.patch("/produits/{produit_id}/stock", dependencies=[Depends(commercant_requis)])
def modifier_stock(produit_id : int, quantite : int):
    with Session(engine) as session:
        produit=session.get(Produit, produit_id)
        if produit is None:
            raise HTTPException(status_code=404 , detail="Produit Introuvable")
        if (produit.stock+quantite<0):
            raise HTTPException(status_code=409, detail=f"Stock Insuffisant, stock actuel : {produit.stock}")
        produit.stock+=quantite
        session.commit()
        session.refresh(produit)
        return produit

@app.patch("/produits/{produit_id}/actif", dependencies=[Depends(commercant_requis)])
def modifier_actif(produit_id : int, actif : bool):
    with Session(engine) as session:
        produit=session.get(Produit,produit_id)
        if produit is None:
            raise HTTPException(status_code=404, detail="Produit Introuvable")
        produit.actif=actif
        session.commit()
        session.refresh(produit)
        return produit

@app.delete("/commandes/{commande_id}", status_code=204)
def supprimer_commande(commande_id:int, utilisateur : Utilisateur = Depends(utilisateur_courant)):
    if utilisateur.role not in (RoleUtilisateur.Client, RoleUtilisateur.Commercant):
        raise HTTPException(status_code=403, detail="Vous n'avez pas les droits")
    with Session(engine) as session:
        commande=session.get(Commande, commande_id)
        if commande is None or (utilisateur.role == RoleUtilisateur.Client and commande.client_id != utilisateur.id):
            raise HTTPException(status_code=404, detail="Commande Introuvable")
        if commande.statut == StatutCommande.livre:
            raise HTTPException(status_code=409, detail="Cette commande est deja livree")
        if (utilisateur.role == RoleUtilisateur.Client and commande.statut != StatutCommande.en_attente):
            raise HTTPException(status_code=409, detail="Vous ne pouvez plus supprimer cette commande")
        session.delete(commande)
        produit = session.get(Produit,commande.produit_id)
        if produit is not None:
            produit.stock += commande.quantite
        session.commit()

@app.delete("/produits/{produit_id}", status_code=204, dependencies=[Depends(commercant_requis)])
def supprimer_produit(produit_id:int):
    with Session(engine) as session:
        produit=session.get(Produit, produit_id)
        if produit is None:
            raise HTTPException(status_code=404, detail="Produit Introuvable")
        commande=session.exec(select(Commande).where(Commande.produit_id==produit_id)).first()
        if commande is not None:
            raise HTTPException(status_code=409 , detail="Ce Produit a ete commande : Voulez vous le desactiver a la place ?")
        session.delete(produit)
        session.commit()

@app.post("/inscription", response_model=UtilisateurPublic, status_code=201)
def inscription(utilisateur : UtilisateurCreation):
    email=utilisateur.email.strip().lower()
    with Session(engine) as session:
        existant=session.exec(select(Utilisateur).where(Utilisateur.email==email)).first()
        if existant is not None:
            raise HTTPException(status_code=409, detail="Cet email existe deja") #action incompatible avec l'etat actuel
        mot_de_passe_hacher=hasher_mot_de_passe(utilisateur.mot_de_passe)
        nouveau_client=Utilisateur(nom=utilisateur.nom, email=email, mot_de_passe_hash=mot_de_passe_hacher)
        session.add(nouveau_client)
        session.commit()
        session.refresh(nouveau_client)
    return nouveau_client

@app.post("/creelivreurs", dependencies = [Depends(commercant_requis)], response_model=UtilisateurPublic, status_code=201)
def incription_Livreur(utilisateur : UtilisateurCreation):
    email = utilisateur.email.strip().lower()
    with Session(engine) as session:
        existant = session.exec(select(Utilisateur).where(Utilisateur.email == email)).first()
        if existant is not None:
            raise HTTPException(status_code=409, detail="Email existant")
        mot_de_passe_hasher = hasher_mot_de_passe(utilisateur.mot_de_passe)
        nouveau_livreur = Utilisateur(nom=utilisateur.nom, email=email, mot_de_passe_hash=mot_de_passe_hasher, role="livreur")
        session.add(nouveau_livreur)
        session.commit()
        session.refresh(nouveau_livreur)
    return nouveau_livreur

@app.post("/connexion")
def connexion(formulaire : OAuth2PasswordRequestForm=Depends()):
    with Session(engine) as session:
        email=formulaire.username.strip().lower()
        existant=session.exec(select(Utilisateur).where(Utilisateur.email==email)).first()
        if existant is None or not verifier_mot_de_passe(formulaire.password,existant.mot_de_passe_hash) :
            raise HTTPException(status_code=401, detail="Identifiants incorrects") # 401 tu n'es pas authentifie
        contenu ={
                    "sub" : str(existant.id),
                    "role" : existant.role.value,
                    "exp" : datetime.now(timezone.utc)+timedelta(minutes=30)
                }
        jeton=jwt.encode(contenu, SECRET_KEY, algorithm="HS256")
        return {"access_token" : jeton, "token_type":"bearer"}

@app.get("/moi", dependencies=[Depends(utilisateur_courant)])
def moi(utilisateur: Utilisateur = Depends(utilisateur_courant)):
    return utilisateur 