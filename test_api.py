from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_connexion_sans_compte():
    reponse = client.post("/connexion",data={"username": "inconnu@gmail.com", "password": "nimportequoi"})
    assert reponse.status_code == 401 # ceci doit etre vrai sinon le test echoue