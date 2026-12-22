import os

if os.path.exists("test.db"):
    os.remove("test.db")
os.environ["DATABASE_URL"]='sqlite:///test.db' # je change la variable d'environnement DATABASE_URL pour utiliser la base test.db

"""

Pour que chaques test cree sa base afin d'eviter une dependance au niveau de la base entre les tests

import pytest
from sqlmodel import SQLModel

@pytest.fixture(autouse=True)
def base_propre():
    from main import engine
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)

"""
