from fastapi.testclient import TestClient
from main import app,Session,engine,Utilisateur,hasher_mot_de_passe,select,SECRET_KEY,jwt,datetime,timedelta,timezone
import pytest

client = TestClient(app)

def test_connexion_sans_compte():
    reponse = client.post("/connexion",data={"username": "inconnu@gmail.com", "password": "nimportequoi"})
    assert reponse.status_code == 401 # ceci doit etre vrai sinon le test echoue

def test_inscription():
    reponse = client.post("/inscription", json={"nom":"Modeste", "email":"Modeste@gmail.com", "mot_de_passe":"12340000"})
    reponse1 = client.post("/inscription", json={"nom":"Modeste", "email":"Modeste.com", "mot_de_passe":"12340000"})
    reponse2 = client.post("/inscription", json={"nom":"Modeste", "email":"Modeste@gmail.com", "mot_de_passe":"1234"})

    assert reponse.status_code == 201
    assert reponse.json()["email"] == "modeste@gmail.com" # response.json() lit le corp de la reponse comme un dictionnaire
    assert "mot_de_passe_hash" not in reponse.json()
    assert reponse1.status_code == 422
    assert reponse2.status_code == 422

def test_inscription_doublon():
    donnees={"nom":"Junior", "email":"JUNIOR@GMAIL.COM", "mot_de_passe":"00001234"}
    reponse = client.post("/inscription", json=donnees)
    assert reponse.status_code == 201
    assert reponse.json()["email"] == 'junior@gmail.com'

    donnees["email"]="Junior@gmail.com"
    reponse = client.post("/inscription", json=donnees)
    assert reponse.status_code == 409

def test_connexion():
    client.post("/inscription", json={"nom":"Arthur", "email":"arthur@gmail.com", "mot_de_passe":"12345678",})
    reponse = client.post("/connexion", data={"username":"arthur@gmail.com", "password":"12345678",})
    assert reponse.status_code == 200
    jeton=reponse.json()["access_token"]

    moi=client.get("/moi", headers={"Authorization":f"Bearer {jeton}"})
    assert moi.status_code == 200
    assert moi.json()["email"] == "arthur@gmail.com"

    sans_jeton=client.get("/moi")
    assert sans_jeton.status_code == 401

def test_connexion_compte_problematique():
    #Inscription
    client.post("/inscription", json={"nom":"Arthur", "email":"arthur@gmail.com", "mot_de_passe":"12345678"})

    # Mauvaise saisie de l'email
    reponse = client.post("/connexion", data={"username":"arthur@gmail.fr", "password":"12345678"})
    assert reponse.status_code == 401
    assert reponse.json()["detail"] == "Identifiants incorrects"

    #  Mauvaise saisie mot de passe
    reponse = client.post("/connexion", data={"username":"arthur@gmail.com", "password":"1234567"})
    assert reponse.status_code == 401
    assert reponse.json()["detail"] == "Identifiants incorrects"

    # Compte jamais cree
    reponse = client.post("/connexion", data={"username":"Abscent@gmail.com","password":"00000000"})
    assert reponse.status_code == 401
    assert reponse.json()["detail"] == "Identifiants incorrects"

    # Connexion reussi
    reponse = client.post("/connexion", data={"username":"arthur@gmail.com", "password":"12345678"})
    assert reponse.status_code == 200
    assert "access_token" in reponse.json()

def entetes_pour(email, role=None): # Pour eviter d'ecrire plusieurs fonctions inscrire et connecter
    email = email.strip().lower()
    if role is not None:
        with Session(engine) as session:
            existant = session.exec(select(Utilisateur).where(Utilisateur.email==email)).first()
            if existant is None:
                session.add(Utilisateur(nom="TestNonClient",email=email,mot_de_passe_hash=hasher_mot_de_passe("12345678"),role=role))
                session.commit()
    else:
        donnees={"nom":"TestClient", "email":email, "mot_de_passe":"12345678"}
        client.post("/inscription",json=donnees)
    reponse = client.post("/connexion", data={"username":email, "password":"12345678"})
    assert reponse.status_code == 200, reponse.text
    return {"Authorization": f"Bearer {reponse.json()['access_token']}"}

def test_inscription_ignore_le_role():
    reponse = client.post("/inscription", json={"nom":"Russe", "email":"russe@gmail.com", "mot_de_passe":"99999999","role":"commercant"}) #on ignore role en silence
    assert reponse.status_code == 201
    assert reponse.json()["role"] == "client"

def test_un_client_ne_voit_pas_la_commande_un_autre():
    X = entetes_pour("X@gmail.com","commercant")
    reponse = client.post('/produits', headers=X, json={"article":"Phone", "prix":55000, "stock":5})
    assert reponse.status_code == 201
    assert reponse.json()["actif"] == True
    produit_id = reponse.json()["id"]

    A = entetes_pour("A@gmail.com")
    reponse = client.post("/commandes", headers=A, json={"produit_id":produit_id, "quantite":1})
    assert reponse.status_code == 201
    id_commandeA=reponse.json()["id"]

    B = entetes_pour("B@gmail.com")
    reponse = client.get(f"/commandes/{id_commandeA}", headers=B)
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == "Commande Introuvable"
    inconnu = client.get("/commandes/9", headers=B)
    assert reponse.status_code == 404
    assert inconnu.json() == reponse.json()

    reponse = client.get("/commandes", headers=A)
    assert reponse.status_code == 200
    assert len(reponse.json()) == 1

def test_ajout_stock_et_client_commande():
    #Commercant cree un produit de stock =2
    X = entetes_pour("X@gmail.com","commercant")
    produit = client.post('/produits', headers=X, json={"article":"Laptop", "prix":505000, "stock":2})
    assert produit.status_code == 201
    id_produit = produit.json()['id']

    #Client en commande 5
    A = entetes_pour("A@gmail.com")
    demande = client.post("/commandes", headers=A, json={"produit_id":id_produit, "quantite":5})
    assert demande.status_code == 409
    assert demande.json()["detail"] == f"Stock limitee a {produit.json()["stock"]} articles"

    #Commercant complete ce produit a 1000
    ajout = 1000 - produit.json()['stock']
    reponse = client.patch(f"/produits/{id_produit}/stock", headers=X, params={"produit_id":id_produit, "quantite":ajout}) #"produit":id_produit n'est pas obligatoire comme il est deja dans les parametres de requetes
    assert reponse.status_code == 200
    assert reponse.json()["id"] == id_produit

    #Client demande 999 de ce produit
    demande = client.post("/commandes", headers=A, json={"produit_id":id_produit, "quantite":999})
    assert demande.status_code == 201
    assert demande.json()["prix_unitaire"] == 505000

    # Commercant verifie le reste =1
    reponse = client.get('/produits', headers=X)
    assert reponse.status_code == 200
    for produit in reponse.json():
        if produit["id"] == id_produit:
            assert produit["stock"] == 1

@pytest.mark.parametrize("role",["client","livreur"]) #Pour faire deux test a la fois a la fois
def test_gestion_stock_et_actifs(role):
    X = entetes_pour("X@gmail.com","commercant")
    produit = client.post('/produits', headers=X, json ={"article":"Frigo", "prix":105000, "stock":10})
    assert produit.status_code == 201
    id_produit = produit.json()["id"]

    user = entetes_pour(f"{role}@gmail.com", role)

    reponse = client.patch(f"/produits/{id_produit}/stock", headers=user,params={"produit_id":id_produit, "ajout_stock":50})
    assert reponse.status_code == 403
    assert produit.json()["stock"] == 10

    reponse = client.patch(f"/produits/{id_produit}/actif", headers=user,params={"produit_id":id_produit, "actif":False})
    assert reponse.status_code == 403
    assert produit.json()["actif"] == True

def test_suppresion_une_commande_en_attente_et_prete_par_le_client_et_commercant():
    #Creation d'un produit
    X = entetes_pour("X@gmail.com","commercant")
    produit = client.post("/produits", headers=X, json={"article":"Bouteille eau", "prix":350, "stock":7})
    assert produit.status_code == 201
    id_produit = produit.json()["id"]

    #Passer la commande
    A = entetes_pour("A@gmail.com")
    comm = client.post("/commandes", headers= A, json={"produit_id":id_produit, "quantite":3})
    assert comm.status_code == 201
    produit = client.get(f"/produits/{id_produit}", headers=X)
    assert produit.json()["stock"] == 4
    id_command = comm.json()["id"]

    # Suppression de la commande par client
    comm = client.delete(f"/commandes/{id_command}", headers=A)
    assert comm.status_code == 204
    produit = client.get(f"/produits/{id_produit}", headers=X)
    assert produit.json()["stock"] == 7

    # Repasser la commande
    comm = client.post("/commandes", headers= A, json={"produit_id":id_produit, "quantite":6})
    assert comm.status_code == 201
    produit = client.get(f"/produits/{id_produit}", headers=X)
    assert produit.json()["stock"] == 1
    id_command = comm.json()["id"]

    #Commercant change le statut a pret
    statut = client.patch(f"/commandes/{id_command}/statut", headers=X, params={"statut":"pret"})
    assert statut.status_code == 200
    assert statut.json()["statut"] == "pret"
    produit = client.get(f"/produits/{id_produit}", headers=X)
    assert produit.json()["stock"] == 1
    

    # Essaie de suppression par client et commercant
    Asupp = client.delete(f"/commandes/{id_command}", headers=A)
    Xsupp = client.delete(f"/commandes/{id_command}", headers=X)
    assert Asupp.status_code == 409
    assert Xsupp.status_code == 204
    reponse = client.get(f"/produits/{id_produit}", headers=X)
    assert reponse.json()["stock"] == 7

def test_commande_produit_innactif_et_demande_superieur_au_stock():
    # Creation du produit
    X = entetes_pour("X@gmail.com","commercant")
    produit = client.post("/produits", headers=X, json={"article":"Bouteille eau", "prix":350, "stock":7, "actif":False})
    assert produit.status_code == 201
    id_produit = produit.json()["id"]

    # Commande produit inactif
    A = entetes_pour("A@gmail.com")
    command = client.post("/commandes", headers=A, json={"produit_id":id_produit, "quantite":1})
    assert command.status_code == 409
    reponse = client.get(f"/produits/{id_produit}", headers=X)
    assert reponse.json()["stock"] == 7

    # Commande quantite superieur au stock
    produit = client.patch(f"/produits/{id_produit}/actif", headers=X, params={"actif":True})
    assert produit.status_code == 200
    command = client.post("/commandes", headers=A, json={"produit_id":id_produit, "quantite":10})
    assert command.status_code == 409
    reponse = client.get(f"/produits/{id_produit}", headers=X)
    assert reponse.json()["stock"] == 7

def test_commercant_passe_une_commande_et_livreur_supprime_une_commande_dun_client_et_livreur_veut_recuperer_une_commande_en_attente_et_prete():
    liv = entetes_pour("livreur@gmail.com","livreur")
    X = entetes_pour("X@gmail.com","commercant")
    A = entetes_pour("A@gmail.com")

    # Commercant cree le produit 
    produit = client.post("/produits", headers=X, json={"article":"Laptops", "prix":505000, "stock":10})
    assert produit.json()["article"] == "Laptops"
    assert produit.json()["stock"] == 10
    id_produit = produit.json()["id"]

    
    # Client passe la commande
    command = client.post("/commandes", headers=A, json={"produit_id":id_produit, "quantite":5})
    assert command.json()["produit_id"] == id_produit
    assert command.status_code == 201
    assert command.json()["quantite"] == 5
    id_command = command.json()["id"]
    comman = client.get(f"/commandes/{id_command}", headers=A)
    assert comman.status_code == 200
    produit = client.get(f"/produits/{id_produit}", headers=X)
    assert produit.json()["stock"] == 5

    # Livreur veut supprimer la commande
    reponse = client.delete(f"/commandes/{id_command}", headers= liv)
    assert reponse.status_code == 403
    assert reponse.json()["detail"] == "Vous n'avez pas les droits"
    command = client.get(f"/commandes/{id_command}", headers=A)
    assert command.status_code == 200
    assert command.json()["quantite"] == 5

    # Livreur veut recuperer une comande en attente
    reponse = client.get(f"/commandes/{id_command}", headers=liv)
    assert reponse.status_code == 404

    # Livreur voit les commandes pretes
    pret = client.patch(f"/commandes/{id_command}/statut", headers=X, params={"statut":"pret"})
    assert pret.status_code == 200
    assert pret.json()["statut"] == "pret"
    reponse = client.get(f"/commandes/{id_command}", headers=liv)
    assert reponse.status_code == 200

    # Commercant passe la comamande
    command = client.post(f"/commandes", headers=X, json={"produit_id":id_produit, "quantite":3})
    assert command.status_code == 403
    command = client.get(f"/commandes/{id_command}", headers=X)
    assert command.json()["quantite"] == 5
    produit = client.get(f"/produits/{id_produit}", headers=X)
    assert produit.status_code == 200
    assert produit.json()["stock"] == 5

def test_inscription_livreur_par_un_non_connecte_client_et_un_commercant():
    # Creation d'un livreur par une personne non connecte
    livreur = client.post("/creelivreurs", json={"nom":"Nomlivreur", "email":"emaillivreur@gmail.com", "mot_de_passe":"passwordlivreur"})
    assert livreur.status_code == 401

    # Creation d'un livreur par un client
    A = entetes_pour("A@gmail.com")
    livreur = client.post("/creelivreurs", headers=A, json={"nom":"Nomlivreur", "email":"emaillivreur@gmail.com", "mot_de_passe":"passwordlivreur"})
    assert livreur.status_code == 403
    assert livreur.json()["detail"] == "Reserve aux commercants"

    # Creation d'un livreur par un commercant
    X = entetes_pour("X@gmail.com","commercant")
    livreur = client.post("/creelivreurs", headers=X, json={"nom":"Nomlivreur", "email":"emaillivreur@gmail.com", "mot_de_passe":"passwordlivreur"})
    assert livreur.status_code == 201
    assert livreur.json()["role"] == "livreur"

    # Conflit d'email lors de la creation d'un livreur
    livreur = client.post("/creelivreurs", headers=X, json={"nom":"Nomlivreur1", "email":"emaillivreur@gmail.com", "mot_de_passe":"passwordlivreur1"})
    assert livreur.status_code == 409
    assert livreur.json()["detail"] == "Email existant"

def test_commercant_et_client_supprimes_commande_livree():
    X = entetes_pour("X@gmail.com","commercant")
    A = entetes_pour("A@gmail.com")

    # Commercant cree le produit
    produit = client.post("/produits", headers=X, json={"article":"Telephones", "prix": 55000, "stock":50})
    assert produit.status_code == 201
    assert produit.json()["article"] == "Telephones"
    id_produit = produit.json()["id"]

    # Client commande le produit
    command = client.post("/commandes", headers=A, json={"produit_id":id_produit,"quantite":2})
    assert command.status_code == 201
    assert command.json()["produit_id"] == id_produit
    id_command = command.json()["id"]
    reponse = client.get(f"/produits/{id_produit}", headers=X)
    assert reponse.json()["stock"] == 48

    # Commercant livre le produit
    livre = client.patch(f"/commandes/{id_command}/statut", headers=X, params={"statut":"livre"})
    assert livre.status_code == 200
    reponse = client.get(f"/commandes/{id_command}", headers=A)
    assert reponse.json()["statut"] == "livre"

    # Commercant et client essaies de supprimer la commande
    ClientSupp = client.delete(f"/commandes/{id_command}", headers=A)
    CommerSupp = client.delete(f"/commandes/{id_command}", headers=X)
    assert ClientSupp.status_code == CommerSupp.status_code == 409
    assert ClientSupp.json()["detail"] == CommerSupp.json()["detail"] == "Cette commande est deja livree"
    verif = client.get(f"/commandes/{id_command}", headers=A)
    assert "produit_id" in verif.json()

def test_diminution_du_stock_du_produit_en_dessous_du_stock():
    X = entetes_pour("X@gmail.com","commercant")
    
    # Commercant cree le produit
    produit = client.post("/produits", headers=X, json={"article":"Telephones", "prix": 55000, "stock":50})
    assert produit.status_code == 201
    assert produit.json()["article"] == "Telephones"
    id_produit = produit.json()["id"]

    # Commercant diminue le stock
    diminue = client.patch(f"/produits/{id_produit}/stock", headers=X, params={"quantite":-27})
    assert diminue.status_code ==200
    reponse = client.get(f"/produits/{id_produit}",headers=X)
    assert reponse.status_code == 200
    assert reponse.json()["stock"] == 23

    # Commercant diminue le stock en dessous du reste
    diminue = client.patch(f"/produits/{id_produit}/stock", headers=X, params={"quantite":-30})
    assert diminue.status_code ==409
    reponse = client.get(f"/produits/{id_produit}",headers=X)
    assert reponse.status_code == 200
    assert reponse.json()["stock"] == 23

def fabriquer_jeton(sub, minutes, cle=None):
    contenu={
        "sub":sub,
        "role":"client",
        "exp": datetime.now(timezone.utc)+timedelta(minutes=minutes)
    }
    jeton = jwt.encode(contenu,cle or SECRET_KEY,algorithm="HS256")
    return jeton

@pytest.mark.parametrize("jeton",[
    fabriquer_jeton("1",-5),
    fabriquer_jeton("1",30,"Mauvaise cle de test de minimum 32 caracteres"),
    "je teste",
    fabriquer_jeton("9999",30)
])
def test_jeton(jeton):
    reponse = client.get("/moi",headers={"Authorization":f"Bearer {jeton}"})
    assert reponse.status_code == 401