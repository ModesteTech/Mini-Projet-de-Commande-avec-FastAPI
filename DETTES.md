# DETTES

- Contraintes sur le mot de passe a mettre avant le deploiement
- Tester la valididte et l'expiration du jeton
- Pense a supprimer les utilisateurs autres que le commercant dans seed.py
- Le livreur doit pouvoir changer le statut d'un produit
- Le client ne voit pas le stock des produits lorsqu'il demande un produit


## Plus Tard
- Condition de concurrence : Deux commandes simultannees sur le dernier article
- Migrations : la base est supprimee a chaques changement de structure
- Apres un delai ecoule les requetes ne sont plus prises en comptes et renvoient une erreur (reconnexion apres 30 minutes)
- Le commercant gere les trois statuts hors le statut livre est reserve au client (Plus tard il faudrait que minimum deux(le client et soit le livreur ou le commercant) confirme la livraison aveant de mettre statut_definitif livre)
- incription client et Livreur ont une meme logique a simplifier\
- 'inscription avec un email déjà pris révèle l'existence d'un compte. (Plus tard)
- quand l'email n'existe pas, ta route répond tout de suite, alors qu'avec un email existant, le calcul Argon2 prend un moment. Un attaquant qui mesure le temps de réponse peut deviner quels emails ont un compte, même avec un message identique.
- Passer le statut des commandes supprimees a annule
- Sur actif on a le choix sur les autres options et plus sur celle ou on se trouve deja
- Les clients ne doivent pas voir le stock d'un produit
- Tester que le livreur liste uniquement les commandes qui ont le statut pret
- Tester que tout le monde voit seulement la liste des produits avec true sauf le commercant
- Lorsqu'on ajoute le meme article avec le meme prix ca incremente simplement
- Tester la suppression d'un produit commande
- Le client oit pouvoir modifier la quantite d'un produit commande et non livree
- Quand le stock d'un produit passe a zero son actif passe directement a inactif
- Tester reserve au client, au livreur