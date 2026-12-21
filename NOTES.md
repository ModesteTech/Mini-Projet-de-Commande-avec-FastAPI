# Notes

# Bon a savoir

- seed.py pour faciliter les tests a la main
- data = { } envoie un formulaire
- json = { } envoie du json
- lorsque tu executes pytest -v pour le test cela execute d'abord conftest avant test_api
- Pour savoir ce qui est deja teste: pytest --cov -main (Apres avoir installer pytest-cov)
- Pour savoir les lignes pas encore teste: pytest --cov=main --cov-report=term-missing

## Codes HTTP

- 200 : Reussites
- 201 : Nouvelle ressource cree
- 204 : Succes rien a renvoyer
- 400 : Requete valide mais refusee
- 401 : Pas authentifie
- 403 : Tu n'a pas les droits
- 404 : Introuvable
- 405 : Methode non autorisees
- 409 : Action Incompatible
- 422 : Donnees invalides

## Conventions

- Fichier de test : Nom qui commence par test_
- Fonctions de test : Nom qui commence par test_
