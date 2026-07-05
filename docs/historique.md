# Historique backend du projet

Ce document sert a suivre l'avancement backend du projet de gestion et scan de tickets QR.

Il contient :

* les decisions prises.
* les fichiers de documentation crees.
* les elements backend deja analyses.
* les prochaines etapes backend recommandees.
* le plan d'implementation backend.
* les points a clarifier.

## 2026-07-05

### Endpoint de changement de mot de passe

Fichiers modifies :

* `accounts/serializers.py`
* `accounts/views.py`
* `accounts/urls.py`
* `docs/endpoint.md`
* `docs/historique.md`

Details importants :

* Ajout de l'endpoint `POST /api/v1/auth/password/change/`.
* Permet a un utilisateur connecte de modifier son mot de passe en renseignant son `old_password` et son `new_password`.
* Validation de l'ancien mot de passe et respect des regles de securite Django pour le nouveau.

### Session unique par utilisateur a la connexion

Fichiers modifies :

* `accounts/serializers.py`
* `docs/historique.md`

Details importants :

* Lors d'une nouvelle connexion (`LoginSerializer`), tous les anciens tokens de l'utilisateur (presents dans `OutstandingToken`) sont mis en liste noire (`BlacklistedToken`).
* Cela revoque toutes les autres sessions actives de l'utilisateur.
* Il n'est desormais possible d'avoir qu'une seule session active a la fois par utilisateur.

### Support des numeros de ticket en doublon selon le type

Fichiers modifies :

* `tickets/models.py`
* `tickets/services.py`
* `docs/historique.md`

Details importants :

* `Ticket.numero_ticket` n'est plus globalement unique (`unique=True` retire).
* Une contrainte `UniqueConstraint` a ete ajoutee pour garantir l'unicite de la combinaison `numero_ticket` et `ticket_type`.
* Le service d'import CSV a ete mis a jour pour verifier les doublons de `numero_ticket` en prenant en compte le `ticket_type`.
* Cela permet d'importer des fichiers avec les memes numeros de ticket si le type de ticket est different.

### Liste des tickets sans pagination

Fichiers modifies :

* `tickets/views.py`
* `tickets/tests.py`
* `docs/endpoint.md`
* `docs/historique.md`

Details importants :

* `GET /api/v1/tickets/` retourne maintenant tous les tickets correspondant aux filtres.
* le format de reponse reste `count` et `results`.
* les autres listes paginees ne sont pas modifiees.

Tests ajoutes :

* verification qu'une liste de plus de 20 tickets retourne tous les tickets.

### Configuration URL frontend pour reset password

Fichiers modifies :

* `ticket_qr_scanner/settings.py`
* `accounts/tests.py`
* `docs/historique.md`

Details importants :

* `FRONTEND_BASE_URL` est ajoute avec `http://localhost:5173` par defaut.
* `PASSWORD_RESET_CONFIRM_URL` est construit sur l'URL frontend par defaut.
* les emails de definition ou reinitialisation de mot de passe pointent maintenant vers le frontend.

### Configuration CORS

Fichiers modifies :

* `ticket_qr_scanner/settings.py`
* `docs/historique.md`

Details importants :

* `django-cors-headers` est utilise pour gerer les requetes CORS.
* `corsheaders` est ajoute dans `INSTALLED_APPS`.
* `corsheaders.middleware.CorsMiddleware` est place avant `CommonMiddleware`.
* `CORS_ALLOWED_ORIGINS` contient `http://localhost:5173` par defaut pour le frontend local.
* `CORS_ALLOW_ALL_ORIGINS` est active par defaut pour autoriser toutes les origines en developpement.

### Ajustement des endpoints dashboard avec la documentation

Fichiers modifies :

* `dashboard/tests.py`
* `docs/endpoint.md`

Details importants :

* les routes `dashboard` restent conformes au prefixe `/api/v1/dashboard`.
* les statistiques globales restent reservees au role `admin`.
* `scanner-stats` retourne les statistiques de l'utilisateur connecte, y compris si cet utilisateur est admin.
* `recent-scans` conserve une limite entre 1 et 100.

Tests ajoutes :

* acces anonyme refuse aux statistiques globales.
* statistiques propres d'un admin sur `scanner-stats`.
* filtre `date_from` sur les statistiques scanner.
* validation de `date_to` invalide.
* limite par defaut de `recent-scans`.
* limites non entiere et superieure a 100 refusees.

### Ajustement des endpoints scans avec la documentation

Fichiers modifies :

* `scans/tests.py`
* `docs/endpoint.md`

Details importants :

* les routes `scans` restent conformes au prefixe `/api/v1`.
* le scan reste autorise pour les utilisateurs actifs connectes, admin ou scanner.
* un scanner desactive apres emission d'un access token est bloque par SimpleJWT avec une reponse `401`.
* le detail d'un scan appartenant a un autre scanner reste masque en `404`, afin de ne pas exposer l'existence d'un historique non autorise.

Tests ajoutes :

* scan valide effectue par un admin.
* scanner desactive apres login bloque avec son ancien token.
* filtres invalides `result`, `ticket_type`, `scanner` et `date_from`.
* consultation du detail d'historique par admin.
* consultation du detail de son propre historique par scanner.

### Ajustement des endpoints tickets avec la documentation

Fichiers modifies :

* `tickets/tests.py`
* `docs/endpoint.md`

Details importants :

* les routes `tickets` et `ticket-imports` restent conformes au prefixe `/api/v1`.
* la documentation precise que `created_by` et `imported_by` sont retournes comme objets courts contenant `id` et `email`.
* l'import CSV conserve le comportement le plus utile pour le projet : les lignes valides sont importees, les lignes rejetees sont retournees dans `errors`.
* la documentation retire les doublons CSV des erreurs fatales `409` pour les decrire comme erreurs de ligne lorsque l'import partiel reste possible.

Tests ajoutes :

* creation manuelle avec champs obligatoires manquants.
* filtre ticket invalide.
* modification avec `code_qr` en doublon.
* suppression multiple sans ticket existant.
* import d'un fichier non CSV.
* filtre d'import invalide.
* filtre invalide sur les tickets d'un import.
* suppression des tickets d'un import vide.

### Ajustement des endpoints accounts avec la documentation

Fichiers modifies :

* `accounts/serializers.py`
* `accounts/views.py`
* `accounts/tests.py`
* `docs/endpoint.md`

Details importants :

* `POST /api/v1/auth/login/` retourne maintenant `400` si l'email ou le mot de passe est manquant.
* `POST /api/v1/auth/password-reset/confirm/` retourne maintenant `401` pour un token invalide ou expire et `404` pour un utilisateur introuvable.
* `POST /api/v1/scanners/` exige explicitement `email`, `first_name` et `last_name`.
* `POST /api/v1/scanners/{id}/send-password-reset/` distingue un utilisateur introuvable (`404`) d'un compte qui existe mais n'est pas scanner (`422`).
* `POST /api/v1/auth/token/refresh/` garde la rotation SimpleJWT des refresh tokens et la documentation precise que le nouveau `refresh` est retourne avec le nouvel `access`.

Tests ajoutes ou ajustes :

* login avec mot de passe manquant.
* refresh JWT avec retour du nouveau refresh token.
* creation scanner sans nom complet.
* confirmation reset password avec token invalide.
* confirmation reset password avec utilisateur introuvable.
* renvoi reset password sur un compte non scanner.

## 2026-07-04

### Lecture du cahier des charges

Le fichier `docs/cdc.md` a ete lu et analyse.

Points principaux identifies :

* application web Django de gestion de tickets d'evenement.
* import initial des tickets depuis des fichiers CSV.
* stockage permanent des tickets en base de donnees.
* scan des tickets par QR code.
* historique de toutes les tentatives de scan.
* gestion de deux roles : `admin` et `scanner`.
* creation de comptes scanners par l'administrateur.
* envoi d'un email de reinitialisation de mot de passe aux scanners.
* endpoints backend pour le dashboard administrateur avec statistiques.
* filtres backend sur les tickets, les imports et les historiques.

### Decisions sur les apps Django

Les apps retenues pour le projet sont :

* `accounts`
* `tickets`
* `scans`
* `dashboard`

Decision importante :

* l'app `core` ne sera pas creee.

Raison du decoupage :

* `accounts` gere les utilisateurs, roles et scanners.
* `tickets` gere les tickets et les imports CSV.
* `scans` gere le scan QR et l'historique.
* `dashboard` gere les endpoints de statistiques et les donnees d'administration.

### Creation du document des modeles

Fichier cree :

* `docs/models.md`

Contenu ajoute :

* liste des modeles par app.
* champs recommandes.
* relations entre modeles.
* contraintes principales.
* regles metier de base.

Modeles retenus :

* `accounts.User`
* `accounts.UserActivityLog` optionnel.
* `tickets.TicketImport`
* `tickets.Ticket`
* `scans.ScanHistory`

L'app `dashboard` ne contient pas de modele obligatoire au depart.

### Creation du document des endpoints

Fichier cree :

* `docs/endpoint.md`

Contenu ajoute :

* endpoints d'authentification.
* endpoints de gestion des scanners.
* endpoints de gestion des tickets.
* endpoints d'import CSV.
* endpoints de scan QR.
* endpoints d'historique.
* endpoints backend de dashboard.
* endpoints optionnels de logs d'activite.
* payloads attendus.
* reponses de succes.
* cas d'erreur possibles.

Convention API proposee :

* prefixe : `/api/v1`
* format : JSON
* upload CSV : `multipart/form-data`
* authentification : SimpleJWT
* roles : `admin`, `scanner`

### Creation du plan d'implementation backend

Fichier cree :

* `docs/plan.md`

Contenu ajoute :

* phases d'implementation backend.
* ordre recommande de developpement.
* livrables par phase.
* validations par phase.
* tests backend prioritaires.

### Initialisation du projet Django

Fichiers et dossiers crees :

* `manage.py`
* `ticket_qr_scanner/`
* `accounts/`
* `tickets/`
* `scans/`
* `dashboard/`

Configuration ajoutee :

* Django REST Framework ajoute dans `INSTALLED_APPS`.
* SimpleJWT ajoute avec blacklist des refresh tokens.
* `AUTH_USER_MODEL` configure sur `accounts.User`.
* base SQLite configuree pour le developpement.
* configuration PostgreSQL preparee via variables d'environnement.
* prefixe API prepare avec `/api/v1/`.

Apps creees :

* `accounts`
* `tickets`
* `scans`
* `dashboard`

Decision respectee :

* aucune app `core` n'a ete creee.

### Creation des modeles initiaux

Modeles crees :

* `accounts.User`
* `tickets.TicketImport`
* `tickets.Ticket`
* `scans.ScanHistory`

Details importants :

* `accounts.User` utilise l'email comme identifiant de connexion.
* `accounts.User` contient le role `admin` ou `scanner`.
* `Ticket.numero_ticket` est unique.
* `Ticket.code_qr` est unique.
* `Ticket.import_batch` est optionnel pour permettre les tickets crees manuellement.
* `TicketImport` supprime ses tickets lies en cascade.
* `ScanHistory.ticket` est optionnel et passe a `NULL` si le ticket lie est supprime, afin de conserver l'historique.
* le modele optionnel `accounts.UserActivityLog` n'a pas encore ete retenu.

### Creation et application des migrations

Migrations creees :

* `accounts/migrations/0001_initial.py`
* `tickets/migrations/0001_initial.py`
* `scans/migrations/0001_initial.py`

Commandes executees :

* `.venv/bin/python manage.py makemigrations`
* `.venv/bin/python manage.py migrate`
* `.venv/bin/python manage.py check`
* `.venv/bin/python manage.py makemigrations --check --dry-run`

Resultat :

* migrations generees avec succes.
* migrations appliquees sur SQLite avec succes.
* `manage.py check` ne signale aucun probleme.
* aucune migration en attente.

### Authentification et comptes scanners

Fichiers ajoutes ou modifies :

* `accounts/serializers.py`
* `accounts/permissions.py`
* `accounts/services.py`
* `accounts/views.py`
* `accounts/urls.py`
* `accounts/tests.py`
* `ticket_qr_scanner/settings.py`
* `ticket_qr_scanner/exceptions.py`

Endpoints implementes :

* `POST /api/v1/auth/login/`
* `POST /api/v1/auth/logout/`
* `POST /api/v1/auth/token/refresh/`
* `GET /api/v1/auth/me/`
* `POST /api/v1/auth/password-reset/request/`
* `POST /api/v1/auth/password-reset/confirm/`
* `GET /api/v1/scanners/`
* `POST /api/v1/scanners/`
* `GET /api/v1/scanners/<id>/`
* `PATCH /api/v1/scanners/<id>/`
* `POST /api/v1/scanners/<id>/activate/`
* `POST /api/v1/scanners/<id>/deactivate/`
* `POST /api/v1/scanners/<id>/send-password-reset/`

Details importants :

* les reponses API sont enveloppees avec `success`, `message` et `data` ou `errors`.
* un admin peut creer un compte scanner sans mot de passe en clair.
* un email de definition ou reinitialisation de mot de passe est envoye au scanner.
* le backend email local est configure en SMTP MailHog sur `127.0.0.1:1025`.
* les scanners inactifs ne peuvent pas se connecter.
* les refresh tokens des utilisateurs inactifs sont refuses.
* les endpoints scanners sont proteges par le role `admin`.
* un gestionnaire d'exceptions DRF uniforme a ete ajoute.

Tests ajoutes :

* login admin et recuperation du profil.
* refresh JWT.
* creation scanner par admin avec envoi email.
* creation scanner refusee pour un scanner.
* login refuse pour scanner inactif.
* activation et desactivation scanner.
* confirmation de reinitialisation de mot de passe.

Commandes executees :

* `.venv/bin/python manage.py test accounts`
* `.venv/bin/python manage.py check`
* `.venv/bin/python manage.py makemigrations --check --dry-run`

Resultat :

* 7 tests `accounts` passent.
* `manage.py check` ne signale aucun probleme.
* aucune migration en attente.

### Configuration SMTP locale

Decision technique :

* utiliser MailHog en local pour capturer les emails de reinitialisation de mot de passe.

Configuration par defaut :

* `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`
* `EMAIL_HOST=127.0.0.1`
* `EMAIL_PORT=1025`
* `EMAIL_USE_TLS=False`
* `EMAIL_USE_SSL=False`

Commandes executees :

* `.venv/bin/python manage.py check`
* `.venv/bin/python manage.py makemigrations --check --dry-run`

Resultat :

* configuration Django valide.
* aucune migration en attente.

### API tickets

Fichiers ajoutes ou modifies :

* `tickets/serializers.py`
* `tickets/views.py`
* `tickets/urls.py`
* `tickets/tests.py`

Endpoints implementes :

* `GET /api/v1/tickets/`
* `POST /api/v1/tickets/`
* `GET /api/v1/tickets/<id>/`
* `PATCH /api/v1/tickets/<id>/`
* `DELETE /api/v1/tickets/<id>/`
* `POST /api/v1/tickets/bulk-delete/`

Details importants :

* les endpoints tickets sont reserves au role `admin`.
* un admin peut creer un ticket manuellement.
* `created_by` est renseigne automatiquement avec l'utilisateur admin connecte.
* les doublons `numero_ticket` et `code_qr` retournent une erreur `409`.
* la liste des tickets supporte les filtres `ticket_type`, `status`, `scanner`, `import_batch`, `numero_ticket`, `search`, `scanned_at_from` et `scanned_at_to`.
* la suppression simple retourne `204`.
* la suppression multiple retourne le nombre de tickets supprimes.

Tests ajoutes :

* creation manuelle de ticket par admin.
* acces tickets refuse pour scanner.
* doublon `numero_ticket`.
* doublon `code_qr`.
* filtres tickets.
* modification de ticket.
* suppression simple.
* suppression multiple.

Commandes executees :

* `.venv/bin/python manage.py test tickets`
* `.venv/bin/python manage.py test accounts tickets`
* `.venv/bin/python manage.py check`
* `.venv/bin/python manage.py makemigrations --check --dry-run`

Resultat :

* 8 tests `tickets` passent.
* 15 tests `accounts tickets` passent.
* `manage.py check` ne signale aucun probleme.
* aucune migration en attente.

### Import CSV

Fichiers ajoutes ou modifies :

* `tickets/services.py`
* `tickets/serializers.py`
* `tickets/views.py`
* `tickets/urls.py`
* `tickets/tests.py`

Endpoints implementes :

* `GET /api/v1/ticket-imports/`
* `POST /api/v1/ticket-imports/`
* `GET /api/v1/ticket-imports/<id>/`
* `GET /api/v1/ticket-imports/<id>/tickets/`
* `DELETE /api/v1/ticket-imports/<id>/`
* `DELETE /api/v1/ticket-imports/<id>/tickets/`

Details importants :

* les endpoints d'import CSV sont reserves au role `admin`.
* l'upload CSV utilise `multipart/form-data`.
* les colonnes obligatoires sont `numero_ticket`, `code_qr` et `statut`.
* les statuts acceptes sont `non_utilise` et `utilise`.
* le type de ticket est choisi au moment de l'import avec `standard`, `vip` ou `vip_10`.
* les lignes invalides sont rejetees avec un rapport d'erreurs.
* les lignes valides creent un `TicketImport` et des `Ticket`.
* les doublons de `numero_ticket` et `code_qr` dans le fichier ou en base sont detectes.
* si aucune ligne n'est valide, l'import retourne `422` et ne cree pas de `TicketImport`.
* la suppression d'un import supprime ses tickets lies.
* il est possible de supprimer les tickets d'un import sans supprimer l'import.

Tests ajoutes :

* import CSV valide.
* import CSV avec erreurs ligne par ligne.
* import CSV avec colonnes manquantes.
* import CSV sans ligne valide.
* import CSV refuse pour scanner.
* liste des imports.
* liste des tickets lies a un import.
* suppression d'un import avec ses tickets.
* suppression des tickets d'un import sans supprimer l'import.

Commandes executees :

* `.venv/bin/python manage.py test tickets`
* `.venv/bin/python manage.py test accounts tickets`
* `.venv/bin/python manage.py check`
* `.venv/bin/python manage.py makemigrations --check --dry-run`

Resultat :

* 16 tests `tickets` passent.
* 23 tests `accounts tickets` passent.
* `manage.py check` ne signale aucun probleme.
* aucune migration en attente.

### Scan QR et historique

Fichiers ajoutes ou modifies :

* `scans/services.py`
* `scans/serializers.py`
* `scans/views.py`
* `scans/urls.py`
* `scans/tests.py`

Endpoints implementes :

* `POST /api/v1/scans/scan/`
* `GET /api/v1/scans/history/`
* `GET /api/v1/scans/history/<id>/`

Details importants :

* seuls les utilisateurs actifs et authentifies peuvent scanner.
* un scan cree toujours une ligne `ScanHistory`.
* si le ticket est `non_utilise`, il passe a `utilise`.
* `scanned_at` et `scanned_by` sont renseignes au premier scan valide.
* un ticket deja `utilise` n'est pas modifie par un nouveau scan.
* un code QR introuvable cree quand meme un historique avec resultat `invalide`.
* un admin voit tout l'historique.
* un scanner ne voit que son propre historique.
* un scanner ne peut pas filtrer l'historique sur un autre scanner.

Tests ajoutes :

* scan valide.
* scan deja utilise.
* scan invalide.
* scan sans code QR.
* scanner inactif bloque au login.
* historique admin complet.
* historique scanner limite a ses propres scans.
* filtre scanner interdit sur un autre scanner.
* detail d'historique d'un autre scanner refuse.
* filtres historique par resultat et type de ticket.

Commandes executees :

* `.venv/bin/python manage.py test scans`
* `.venv/bin/python manage.py test accounts tickets scans`
* `.venv/bin/python manage.py check`
* `.venv/bin/python manage.py makemigrations --check --dry-run`

Resultat :

* 10 tests `scans` passent.
* 33 tests `accounts tickets scans` passent.
* `manage.py check` ne signale aucun probleme.
* aucune migration en attente.

### Endpoints dashboard

Fichiers ajoutes ou modifies :

* `dashboard/views.py`
* `dashboard/urls.py`
* `dashboard/tests.py`

Endpoints implementes :

* `GET /api/v1/dashboard/stats/`
* `GET /api/v1/dashboard/scanner-stats/`
* `GET /api/v1/dashboard/recent-scans/`

Details importants :

* les statistiques globales sont reservees au role `admin`.
* les statistiques globales comptent les tickets par type, les tickets par statut, le total des scans et les scanners actifs.
* les statistiques scanner comptent les scans de l'utilisateur connecte.
* les statistiques scanner acceptent `date_from` et `date_to`.
* les derniers scans sont reserves au role `admin`.
* `recent-scans` accepte un parametre `limit` entre 1 et 100.

Tests ajoutes :

* statistiques globales admin.
* statistiques globales refusees pour scanner.
* statistiques scanner connecte.
* date invalide refusee pour statistiques scanner.
* derniers scans admin.
* limite invalide refusee.
* derniers scans refuses pour scanner.

Commandes executees :

* `.venv/bin/python manage.py test dashboard`
* `.venv/bin/python manage.py test accounts tickets scans dashboard`
* `.venv/bin/python manage.py check`
* `.venv/bin/python manage.py makemigrations --check --dry-run`

Resultat :

* 7 tests `dashboard` passent.
* 40 tests `accounts tickets scans dashboard` passent.
* `manage.py check` ne signale aucun probleme.
* aucune migration en attente.

## Etat actuel du projet

Le projet contient maintenant une base Django fonctionnelle et une base documentaire.

Fichiers presents dans `docs` :

* `cdc.md`
* `models.md`
* `endpoint.md`
* `plan.md`
* `historique.md`

Fichiers de reference presents a la racine :

* `AGENTS.md`
* `agents.md` est mentionne dans l'historique initial, mais seul `AGENTS.md` est present actuellement.

Code backend Django cree :

* projet `ticket_qr_scanner`.
* apps `accounts`, `tickets`, `scans`, `dashboard`.
* configuration DRF et SimpleJWT.
* modeles initiaux.
* migrations initiales.

Base de donnees :

* SQLite de developpement initialisee avec `db.sqlite3`.

Endpoints backend :

* les routes d'app sont preparees.
* les endpoints d'authentification et de gestion des scanners sont implementes.
* les endpoints tickets sont implementes.
* les endpoints imports CSV sont implementes.
* les endpoints scans et historique sont implementes.
* les endpoints dashboard sont implementes.

## Decisions techniques backend actuelles

Technologie cible :

* Python
* Django
* Django Auth
* Django REST Framework
* SimpleJWT

Base de donnees :

* SQLite en developpement.
* PostgreSQL en production.

### API

Style propose :

* API REST.
* prefixe `/api/v1`.
* reponses JSON uniformes.
* endpoints separes par app backend.
* permissions basees sur les roles `admin` et `scanner`.

Authentification retenue :

* SimpleJWT pour les tokens d'acces et de rafraichissement.
* endpoints de login, refresh et logout bases sur JWT.
* permissions DRF basees sur les roles `admin` et `scanner`.

Hors perimetre de ce fichier :

* interfaces frontend.
* templates HTML.
* styles CSS.
* integration JavaScript du lecteur QR cote navigateur.

## Regles metier importantes

### Import CSV

Le CSV sert uniquement a importer les tickets.

Apres import :

* les tickets sont crees en base de donnees.
* le CSV n'est pas utilise comme stockage permanent.

Colonnes CSV obligatoires :

* `numero_ticket`
* `code_qr`
* `statut`

Statuts acceptes :

* `non_utilise`
* `utilise`

Types de tickets acceptes :

* `standard`
* `vip`
* `vip_10`

### Scan QR

Cas possibles :

* ticket valide.
* ticket deja utilise.
* ticket invalide ou inexistant.

Chaque tentative de scan doit etre enregistree dans `ScanHistory`.

Un ticket valide passe de `non_utilise` a `utilise`.

Un ticket deja utilise ne doit pas etre valide une seconde fois.

### Securite

Regles importantes :

* seuls les utilisateurs connectes peuvent scanner.
* seuls les admins peuvent importer un CSV.
* seuls les admins peuvent supprimer des tickets.
* seuls les admins peuvent creer des scanners.
* un scanner ne voit que son propre historique.
* les mots de passe ne sont jamais envoyes par email.
* les liens de reinitialisation doivent expirer.

## Prochaines etapes backend recommandees

### 1. Initialiser le projet Django

A faire :

* creer le projet Django.
* configurer les settings.
* configurer la base SQLite de developpement.
* installer Django REST Framework.
* installer SimpleJWT.
* configurer les variables d'environnement backend.

### 2. Creer les apps

Apps a creer :

* `accounts`
* `tickets`
* `scans`
* `dashboard`

### 3. Implementer les modeles

Priorite :

1. `accounts.User`
2. `tickets.TicketImport`
3. `tickets.Ticket`
4. `scans.ScanHistory`
5. `accounts.UserActivityLog` si retenu

### 4. Creer les migrations

A faire :

* generer les migrations.
* appliquer les migrations.
* verifier les contraintes d'unicite.

### 5. Implementer l'authentification

A faire :

* connexion.
* deconnexion.
* profil utilisateur.
* creation de scanners.
* reinitialisation de mot de passe.
* activation et desactivation de scanners.

### 6. Implementer les tickets

A faire :

* creation manuelle d'un ticket.
* liste des tickets.
* filtres.
* detail d'un ticket.
* modification d'un ticket.
* suppression d'un ticket.
* suppression multiple.

### 7. Implementer l'import CSV

A faire :

* upload CSV.
* validation des colonnes.
* validation des statuts.
* detection des doublons.
* creation de `TicketImport`.
* creation des `Ticket`.
* rapport des lignes importees et rejetees.

### 8. Implementer le scan

A faire :

* endpoint de scan.
* recherche du ticket par `code_qr`.
* gestion des cas `valide`, `deja_utilise`, `invalide`.
* creation systematique d'un `ScanHistory`.
* mise a jour du ticket valide.

### 9. Implementer les endpoints dashboard

A faire :

* endpoint des statistiques globales.
* endpoint des derniers scans.
* endpoint des statistiques scanner.
* requetes d'agregation backend.
* permissions admin/scanner selon les endpoints.

### 10. Ajouter les tests

Tests recommandes :

* creation scanner.
* login scanner.
* import CSV valide.
* import CSV avec erreurs.
* ajout manuel de ticket.
* scan valide.
* scan deja utilise.
* scan invalide.
* droits admin.
* droits scanner.

## Points a clarifier

Avant implementation complete, il faudra confirmer :

* utiliser un modele `User` personnalise des le depart ?
* quel service email utiliser en production ?
* faut-il garder physiquement les fichiers CSV uploades ?
* faut-il permettre la modification d'un ticket deja utilise ?
* faut-il accepter dans le CSV des tickets avec statut initial `utilise` ?
* quelles actions doivent etre enregistrees dans `UserActivityLog` ?
* quelles donnees exactes exposer dans les endpoints dashboard ?

## Journal rapide

| Date | Action | Resultat |
| --- | --- | --- |
| 2026-07-04 | Lecture de `docs/cdc.md` | Cahier des charges compris et resume |
| 2026-07-04 | Proposition des apps Django | `accounts`, `tickets`, `scans`, `dashboard` |
| 2026-07-04 | Retrait de l'app `core` | Decision validee |
| 2026-07-04 | Creation de `docs/models.md` | Modeles listes par app |
| 2026-07-04 | Creation de `docs/endpoint.md` | Endpoints, payloads, succes et erreurs documentes |
| 2026-07-04 | Creation de `docs/plan.md` | Plan d'implementation backend ajoute |
| 2026-07-04 | Creation de `docs/historique.md` | Suivi d'avancement initialise |
| 2026-07-04 | Adaptation de `docs/historique.md` | Perimetre limite au backend |
| 2026-07-04 | Decision technique auth/API | DRF et SimpleJWT retenus |
| 2026-07-04 | Deplacement de `agents.md` | Fichier place a la racine du projet |
| 2026-07-04 | Creation de `AGENTS.md` | Guide contributeur ajoute a la racine |
| 2026-07-04 | Initialisation Django | Projet `ticket_qr_scanner` cree |
| 2026-07-04 | Creation des apps | `accounts`, `tickets`, `scans`, `dashboard` creees |
| 2026-07-04 | Configuration backend | DRF, SimpleJWT, SQLite et `AUTH_USER_MODEL` configures |
| 2026-07-04 | Creation des modeles initiaux | `User`, `TicketImport`, `Ticket`, `ScanHistory` ajoutes |
| 2026-07-04 | Creation des migrations | Migrations initiales generees |
| 2026-07-04 | Application des migrations | Base SQLite de developpement initialisee |
| 2026-07-04 | Validation Django | `manage.py check` OK et aucune migration en attente |
| 2026-07-04 | Ajout auth JWT | Login, logout, refresh et profil implementes |
| 2026-07-04 | Ajout gestion scanners | Liste, creation, detail, modification, activation et desactivation |
| 2026-07-04 | Ajout reset password | Demande, confirmation et renvoi email implementes |
| 2026-07-04 | Ajout tests accounts | 7 tests API auth/scanners passent |
| 2026-07-04 | Configuration SMTP locale | MailHog configure par defaut sur `127.0.0.1:1025` |
| 2026-07-04 | Ajout API tickets | CRUD tickets admin et suppression multiple implementes |
| 2026-07-04 | Ajout tests tickets | 8 tests API tickets passent |
| 2026-07-04 | Ajout import CSV | Endpoints `ticket-imports` et service de validation CSV implementes |
| 2026-07-04 | Ajout tests import CSV | 16 tests `tickets` passent, 23 tests `accounts tickets` passent |
| 2026-07-04 | Ajout scan QR | Endpoint de scan et historique par role implementes |
| 2026-07-04 | Ajout tests scans | 10 tests `scans` passent, 33 tests `accounts tickets scans` passent |
| 2026-07-04 | Ajout dashboard API | Statistiques globales, stats scanner et derniers scans implementes |
| 2026-07-04 | Ajout tests dashboard | 7 tests `dashboard` passent, 40 tests backend passent |
