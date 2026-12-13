import code

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from enum import Enum
from requests import session
from sqlmodel import SQLModel,Field,Session,create_engine,select

app=FastAPI()

class StatutCommande(str, Enum):
    en_attente="en_attente"
    pret="pret"
    livre="livre"

class Commande(SQLModel, table=True):
    id : int | None =Field(default=None, primary_key=True)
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

class ProduitCreation(SQLModel):
    article : str
    prix : float = Field(gt=0)
    stock : int =Field(ge=0)

engine=create_engine("sqlite:///base.db") # connexion du code avec la base de donnee
SQLModel.metadata.create_all(engine) # creation des tables declarees avec table=True

@app.get("/commandes")
def lister_commander():
    with Session(engine) as session: # ouvre une conversation avec la base de donnee
        requete=select(Commande) #donne moi toutes les lignes de cette table
        resultat=session.exec(requete).all() # execute la requete
        return resultat

@app.get("/commandes/{commande_id}")
def afficher_un_produit(commande_id: int | None=None):
        with Session(engine) as session:
            resultat = session.get(Commande, commande_id)
            if resultat is None:
                raise HTTPException (status_code=404, detail="Produit Introuvable")
            else:
                return resultat

@app.get("/produits")
def lister_produits():
    with Session(engine) as session:
        requete=select(Produit)
        produits=session.exec(requete).all()
        return produits

@app.post("/commandes")
def creer_commande(commande : CommandeCreation):
    with Session(engine) as session:
        produit=session.get(Produit,commande.produit_id)
        if produit is None:
            raise HTTPException(status_code=404, detail="Produit Introuvable")
        elif(commande.quantite>produit.stock):
            raise HTTPException(status_code=400, detail=f"Stock limitee a {produit.stock} articles")
        else:
            nouvelle_commande=Commande(produit_id=produit.id , quantite=commande.quantite , prix_unitaire=produit.prix )
            session.add(nouvelle_commande)
            produit.stock-=nouvelle_commande.quantite
            session.commit()
            session.refresh(nouvelle_commande) #pour charger la commande et recuperer son id
            return nouvelle_commande

@app.post("/produits")
def ajouter_produits(produit_in : ProduitCreation):
    produit=Produit.model_validate(produit_in)
    with Session(engine) as session:
        session.add(produit)
        session.commit()
        session.refresh(produit)
    return produit

@app.patch("/commandes/{commande_id}/statut")
def modifier_statut(commande_id : int, statut: StatutCommande):
    with Session(engine) as session:
        commande=session.get(Commande, commande_id)
        if commande is None:
            raise HTTPException(status_code=404, detail="Commande introuvable")
        commande.statut=statut
        session.commit()
        session.refresh(commande)
    return commande

@app.patch("/produits/{produit_id}/stock")
def modifier_stock(produit_id : int, ajout_stock : int):
    with Session(engine) as session:
        produit=session.get(Produit, produit_id)
        if produit is None:
            raise HTTPException(status_code=404 , detail="Produit Introuvable")
        if (produit.stock+ajout_stock<0):
            raise HTTPException(status_code=400, detail=f"Stock Insuffisant, stock actuel : {produit.stock}")
        produit.stock+=ajout_stock
        session.commit()
        session.refresh(produit)
        return produit

@app.delete("/commande/{commande_id}", status_code=204)
def supprimer_commande(commande_id:int | None=None):
    with Session(engine) as session:
        commande=session.get(Commande, commande_id)
        if commande is None:
            raise HTTPException(status_code=404, detail="Commande Introuvable")
        session.delete(commande)
        session.commit()

@app.delete("/produit/{produit_id}", status_code=204)
def supprimer_produit(produit_id:int | None=None):
    with Session(engine) as session:
        produit=session.get(Produit, produit_id)
        if produit is None:
            raise HTTPException(status_code=404, detail="Commande Introuvable")
        session.delete(produit)
        session.commit()
    