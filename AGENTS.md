# Guide agents IA

Ce fichier indique ce qu'une IA doit lire et respecter avant d'executer une action sur ce projet.

Le projet concerne uniquement le backend Django pour le moment.

Stack backend retenue :

* Python
* Django
* Django REST Framework
* SimpleJWT
* SQLite en developpement
* PostgreSQL en production

## 1. Documents a lire avant toute action

Avant de modifier, creer ou supprimer un fichier, lire dans cet ordre :

1. `docs/cdc.md`
2. `docs/models.md`
3. `docs/endpoint.md`
4. `docs/plan.md`
5. `docs/historique.md`
6. `agents.md`

Objectif :

* comprendre le cahier des charges.
* respecter les apps retenues.
* respecter les modeles prevus.
* respecter les endpoints prevus.
* respecter le plan d'implementation.
* connaitre l'etat actuel du backend.
* eviter de refaire ou contredire une decision deja prise.

## 2. Perimetre actuel

Le perimetre actuel est backend uniquement.

A faire :

* projet Django.
* apps Django.
* modeles.
* serializers DRF.
* views ou viewsets DRF.
* urls API.
* permissions.
* authentification SimpleJWT.
* imports CSV.
* scan QR cote backend.
* historique de scan.
* statistiques backend.
* tests backend.

Hors perimetre pour le moment :

* frontend.
* templates HTML.
* CSS.
* interface graphique.
* integration navigateur du lecteur QR.

## 3. Apps retenues

Creer uniquement ces apps, sauf demande explicite contraire :

* `accounts`
* `tickets`
* `scans`
* `dashboard`

Ne pas creer d'app `core`.

## 4. Modeles attendus

Les modeles de reference sont dans `docs/models.md`.

Modeles principaux :

* `accounts.User`
* `tickets.TicketImport`
* `tickets.Ticket`
* `scans.ScanHistory`

Modele optionnel :

* `accounts.UserActivityLog`

Ne pas ajouter de modele non prevu sans raison claire.

## 5. API et authentification

L'API doit utiliser Django REST Framework.

L'authentification doit utiliser SimpleJWT.

Convention API :

* prefixe : `/api/v1`
* format : JSON
* upload CSV : `multipart/form-data`
* roles : `admin`, `scanner`

Endpoints de reference :

* lire `docs/endpoint.md`.

Plan d'implementation :

* lire `docs/plan.md`.

## 6. Regles de permissions

Regles obligatoires :

* seul un utilisateur connecte peut scanner.
* seul un admin peut importer un CSV.
* seul un admin peut creer un scanner.
* seul un admin peut supprimer des tickets.
* seul un admin peut voir tous les tickets.
* seul un admin peut voir tous les scans.
* un scanner ne voit que son propre historique.
* un scanner desactive ne doit pas pouvoir se connecter ou scanner.

## 7. Regles metier importantes

Import CSV :

* verifier les colonnes `numero_ticket`, `code_qr`, `statut`.
* refuser les statuts invalides.
* refuser les lignes sans numero de ticket.
* refuser les lignes sans code QR.
* detecter les doublons de `numero_ticket`.
* detecter les doublons de `code_qr`.
* creer un `TicketImport`.
* creer les `Ticket` valides en base.

Scan QR :

* toujours creer un `ScanHistory`.
* si le ticket est `non_utilise`, le passer a `utilise`.
* enregistrer `scanned_at`.
* enregistrer `scanned_by`.
* si le ticket est deja utilise, ne pas le modifier.
* si le ticket est introuvable, enregistrer quand meme la tentative.

## 8. Avant d'implementer

Avant de coder :

* verifier l'etat du repository.
* verifier les fichiers existants.
* ne pas ecraser le travail existant.
* respecter les noms deja documentes.
* suivre l'ordre de travail recommande dans `docs/plan.md`.
* privilegier une implementation simple et conforme au cahier des charges.

## 9. Apres chaque action importante

Apres une action importante, mettre a jour `docs/historique.md`.

Actions importantes :

* creation du projet Django.
* creation d'une app.
* creation ou modification de modeles.
* creation de migrations.
* ajout d'endpoints.
* ajout de serializers.
* ajout de permissions.
* ajout de tests.
* modification d'une decision technique.

## 10. Tests attendus

Ajouter des tests backend pour les comportements importants :

* creation scanner.
* login JWT.
* refresh JWT.
* import CSV valide.
* import CSV avec erreurs.
* ajout manuel de ticket.
* scan valide.
* scan deja utilise.
* scan invalide.
* restrictions admin.
* restrictions scanner.
