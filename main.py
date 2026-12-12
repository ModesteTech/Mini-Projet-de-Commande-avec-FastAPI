from fastapi import FastAPI
from pydantic import BaseModel
from enum import Enum
from sqlmodel import SQLModel,Field,Session,create_engine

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
def commander(statut:str | None=None):
    if statut is None:
        return {"message":"tout les produits"}
    else:
        return {"message" : "commandes avec status"} 

@app.get("/salut/{nom}")
def salutation(nom:str):
    return {"message":f"Bonjour {nom}"}

@app.post("/commandes")
def creer_commande(commande : Commande):
    with Session(engine) as session:
        session.add(commande)
        session.commit()
        session.refresh(commande) #pour charger la commande et recuperer son id
        return commande
    