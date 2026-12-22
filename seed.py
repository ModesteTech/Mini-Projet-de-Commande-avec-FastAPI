import os
from sqlmodel import Session
from main import engine, Produit, Utilisateur, hasher_mot_de_passe
from dotenv import load_dotenv

load_dotenv()

COMMERCANT_EMAIL=os.getenv("COMMERCANT_EMAIL").strip().lower()
COMMERCANT_PASSWORD=os.getenv("COMMERCANT_PASSWORD")
mot_de_passe_hasher = hasher_mot_de_passe(COMMERCANT_PASSWORD)

CompteCommercant = Utilisateur(nom="Commercant",email=COMMERCANT_EMAIL,mot_de_passe_hash=mot_de_passe_hasher,role="commercant",)


produits = [
    Produit(article="Telephone", prix=65000,stock=15),
    Produit(article="Laptop", prix=345000,stock=17),
    Produit(article="Frigo", prix=90000,stock=13,actif=False),
    Produit(article="Televiseur", prix=50000,stock=7),
    Produit(article="Modem", prix=15000,stock=10,actif=False),
    Produit(article="Calculatrice", prix=3000,stock=150),
    Produit(article="Desktop", prix=105000,stock=0)
]

mot_de_passe_hash=hasher_mot_de_passe("1111")
mot_de_passe_hash0=hasher_mot_de_passe("0000")
mot_de_passe_hash1=hasher_mot_de_passe("1234")


utilisateurs = [
    Utilisateur(nom="ETO'O",mot_de_passe_hash=mot_de_passe_hash, email="eto'o@gmail.com" ),
    Utilisateur(nom="Messi",mot_de_passe_hash=mot_de_passe_hash0, email="messi@gmail.com", role="commercant"),
    Utilisateur(nom="Livreur",mot_de_passe_hash=mot_de_passe_hash1, email="livreur@gmail.com", role="livreur")
]

with Session(engine) as session:
    session.add(CompteCommercant)
    session.add_all(produits)
    session.add_all(utilisateurs)
    session.commit()