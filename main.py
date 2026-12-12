from fastapi import FastAPI

app=FastAPI()

@app.get("/commandes")
def commander(statut:str | None=None):
    if statut is None:
        return {"message":"tout les produits"}
    else:
        return {"message" : "commandes avec status"} 

@app.get("/salut/{nom}")
def salutation(nom:str):
    return {"message":f"Bonjour {nom}"}