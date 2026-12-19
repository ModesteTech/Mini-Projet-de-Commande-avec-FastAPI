import os

if os.path.exists("test.db"):
    os.remove("test.db")
os.environ["DATABASE_URL"]='sqlite:///test.db' # je change la variable d'environnement DATABASE_URL pour utiliser la base test.db