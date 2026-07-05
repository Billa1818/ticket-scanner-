# Liste des modeles par app

Ce document propose le decoupage des apps Django et la liste des modeles a creer pour l'application de gestion et scan de tickets.

Le plan d'implementation backend est decrit dans `docs/plan.md`.

Apps retenues :

* `accounts`
* `tickets`
* `scans`
* `dashboard`

L'app `core` n'est pas retenue.

## 1. App `accounts`

Cette app gere les utilisateurs, les roles et les comptes scanners.

### Modele `User`

Modele utilisateur personnalise recommande, base sur `AbstractUser` ou `AbstractBaseUser`.

Champs recommandes :

* `email` : email unique, utilise pour la connexion.
* `first_name` : prenom.
* `last_name` : nom.
* `role` : role de l'utilisateur.
* `is_active` : indique si le compte est actif.
* `date_joined` : date de creation du compte.

Valeurs possibles pour `role` :

* `admin`
* `scanner`

Contraintes :

* `email` doit etre unique.
* un scanner inactif ne doit pas pouvoir se connecter.
* un scanner ne doit acceder qu'a ses propres historiques de scan.

Relations :

* un utilisateur admin peut creer des tickets.
* un utilisateur admin peut importer des CSV.
* un utilisateur scanner peut scanner des tickets.

### Modele optionnel `UserActivityLog`

Modele optionnel pour enregistrer les actions importantes.

Champs recommandes :

* `user` : utilisateur lie a l'action.
* `action` : nom de l'action.
* `message` : detail de l'action.
* `created_at` : date de l'action.

Exemples d'actions :

* creation d'un scanner.
* desactivation d'un scanner.
* import CSV.
* suppression de ticket.
* suppression d'un import.
* renvoi d'un email de reinitialisation.

## 2. App `tickets`

Cette app gere les tickets, les imports CSV et l'ajout manuel de tickets.

### Modele `TicketImport`

Represente un fichier CSV importe.

Champs recommandes :

* `file_name` : nom du fichier CSV importe.
* `ticket_type` : type des tickets contenus dans le CSV.
* `imported_by` : administrateur ayant realise l'import.
* `total_rows` : nombre total de lignes lues.
* `valid_rows` : nombre de tickets crees.
* `rejected_rows` : nombre de lignes rejetees.
* `created_at` : date d'importation.

Valeurs possibles pour `ticket_type` :

* `standard`
* `vip`
* `vip_10`

Relations :

* `imported_by` pointe vers `accounts.User`.
* un `TicketImport` peut avoir plusieurs `Ticket`.

Contraintes :

* si un import est supprime, tous ses tickets lies doivent etre supprimes aussi.

### Modele `Ticket`

Represente un ticket importe depuis CSV ou cree manuellement.

Champs recommandes :

* `numero_ticket` : numero unique du ticket.
* `code_qr` : code QR unique.
* `ticket_type` : type du ticket.
* `status` : statut du ticket.
* `import_batch` : import CSV lie, optionnel.
* `scanned_at` : date d'utilisation du ticket, optionnelle.
* `scanned_by` : scanner ayant utilise le ticket, optionnel.
* `created_by` : utilisateur ayant cree le ticket ou realise l'import.
* `created_at` : date de creation.
* `updated_at` : date de modification.

Valeurs possibles pour `ticket_type` :

* `standard`
* `vip`
* `vip_10`

Valeurs possibles pour `status` :

* `non_utilise`
* `utilise`

Relations :

* `import_batch` pointe vers `tickets.TicketImport`.
* `scanned_by` pointe vers `accounts.User`.
* `created_by` pointe vers `accounts.User`.
* un ticket peut avoir plusieurs historiques de scan.

Contraintes :

* `numero_ticket` doit etre unique.
* `code_qr` doit etre unique.
* `ticket_type` doit etre limite a `standard`, `vip`, `vip_10`.
* `status` doit etre limite a `non_utilise`, `utilise`.
* `import_batch` peut etre vide pour les tickets ajoutes manuellement.

Regles metier :

* si un ticket `non_utilise` est scanne, il devient `utilise`.
* lors du premier scan valide, `scanned_at` et `scanned_by` sont renseignes.
* un ticket deja `utilise` ne doit pas etre valide une seconde fois.

## 3. App `scans`

Cette app gere le scan QR et l'historique de toutes les tentatives.

### Modele `ScanHistory`

Represente chaque tentative de scan, qu'elle soit valide, deja utilisee ou invalide.

Champs recommandes :

* `ticket` : ticket trouve, optionnel.
* `scanned_code` : code QR scanne.
* `result` : resultat du scan.
* `message` : message retourne a l'utilisateur.
* `scanner` : utilisateur ayant effectue le scan.
* `created_at` : date du scan.

Valeurs possibles pour `result` :

* `valide`
* `deja_utilise`
* `invalide`

Relations :

* `ticket` pointe vers `tickets.Ticket`.
* `scanner` pointe vers `accounts.User`.

Contraintes :

* `scanned_code` est obligatoire.
* `scanner` est obligatoire.
* `ticket` peut etre vide si le code QR n'existe pas.

Regles metier :

* chaque tentative de scan doit creer une ligne dans `ScanHistory`.
* un scan valide doit modifier le ticket associe.
* un scan deja utilise doit enregistrer la tentative sans modifier le ticket.
* un scan invalide doit enregistrer le code scanne meme sans ticket lie.

## 4. App `dashboard`

Cette app gere les pages du dashboard administrateur et les statistiques.

### Aucun modele obligatoire

L'app `dashboard` peut commencer sans modele.

Elle servira surtout a organiser :

* les vues du dashboard administrateur.
* les statistiques globales.
* les pages de liste et de filtres.
* les routes admin personnalisees.

Statistiques attendues :

* nombre total de tickets.
* nombre de tickets standard.
* nombre de tickets VIP.
* nombre de tickets VIP 10.
* nombre de tickets utilises.
* nombre de tickets non utilises.
* nombre total de scans.
* nombre de scanners actifs.

Filtres admin attendus :

* type de ticket.
* statut du ticket.
* scanner.
* date de scan.
* import CSV.
* numero de ticket.
* resultat de scan.

Filtres scanner attendus :

* date.
* resultat.
* type de ticket.

## Resume des modeles a creer

| App | Modele | Obligatoire |
| --- | --- | --- |
| `accounts` | `User` | Oui |
| `accounts` | `UserActivityLog` | Optionnel |
| `tickets` | `TicketImport` | Oui |
| `tickets` | `Ticket` | Oui |
| `scans` | `ScanHistory` | Oui |
| `dashboard` | Aucun modele au depart | Non |
