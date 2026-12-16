from sqlmodel import Session
from main import engine, Produit, Utilisateur

produits = [
    Produit(article="Telephone", prix=65000,stock=15),
    Produit(article="Laptop", prix=345000,stock=17),
    Produit(article="Frigo", prix=90000,stock=13,actif=False),
    Produit(article="Televiseur", prix=50000,stock=7),
    Produit(article="Modem", prix=15000,stock=10,actif=False),
    Produit(article="Calculatrice", prix=3000,stock=150),
    Produit(article="Desktop", prix=105000,stock=0)
]

with Session(engine) as session:
    session.add_all(produits)
    session.commit()