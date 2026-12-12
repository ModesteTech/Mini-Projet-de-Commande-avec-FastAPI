from fastapi import FastAPI
from pydantic import BaseModel, Field
from enum import Enum

app=FastAPI()

class StatutCommande(str, Enum):
    en_attente="en_attente"
    pret="pret"
    livre="livre"

class Commande(BaseModel):
    article:str
    quantite:int = Field(gt=0)
    statut:StatutCommande=StatutCommande.en_attente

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
def creer_client(client:Commande):
    return client