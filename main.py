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

class  Commande(SQLModel, table=True):
    id : int | None =Field(default=None, primary_key=True)
    article : str
    quantite : int =Field(gt=0)
    prix_unitaire : float= Field(gt=0)
    statut : StatutCommande=StatutCommande.en_attente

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

@app.post("/commandes")
def creer_commande(commande : Commande):
    with Session(engine) as session:
        session.add(commande)
        session.commit()
        session.refresh(commande) #pour charger la commande et recuperer son id
        return commande

@app.patch("/commandes/{commande_id}/statut")
def modifier_statut(commande_id : int, statut: StatutCommande):
    with Session(engine) as session:
        commande=session.get(Commande, commande_id)
        if commande is None:
            raise HTTPException (status_code=404, detail="Commande introuvable")
        commande.statut=statut
        session.commit()
        session.refresh(commande)
    return commande