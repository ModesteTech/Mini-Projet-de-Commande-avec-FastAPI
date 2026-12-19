- Condition de concurrence : Deux commandes simultannees sur le dernier article
- Migrations : la base est supprimee a chaques changement de structure
- Contraintes sur le mot de passe a mettre avant le deploiement
- Apres un delai ecoule les requetes ne sont plus prises en comptes et renvoient une erreur (reconnexion apres 30 minutes)
- Le commercant gere les trois statuts hors le statut livre est reserve au client (Plus tard il faudrait que minimum deux(le client et soit le livreur ou le commercant) confirme la livraison aveant de mettre statut_definitif livre) 
- Le livreur doit voir les commandes pretes 
- e rôle est choisi à l'inscription : n'importe qui peut se déclarer commerçant. À retirer avant tout déploiement.
- 'inscription avec un email déjà pris révèle l'existence d'un compte.
- quand l'email n'existe pas, ta route répond tout de suite, alors qu'avec un email existant, le calcul Argon2 prend un moment. Un attaquant qui mesure le temps de réponse peut deviner quels emails ont un compte, même avec un message identique.
- Le livreur ne voit aucune commande en dehors de ceux qui sont « prêtes »
- Passer le statut des commandes supprimees a annule
- Sur actif on a le choix sur les autres options et plus sur celle ou on se trouve deja
- Fait bien le test avec parametre la

Format de l'email invalide à l'inscription : 422.
Produit inactif : la commande est refusée (quel code as-tu choisi ?).
Suppression d'un produit déjà commandé : 409.