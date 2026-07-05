# Plan d'implementation backend

Ce document decrit le plan d'implementation backend du projet Django de gestion et scan de tickets QR.

Il complete :

* `docs/cdc.md`
* `docs/models.md`
* `docs/endpoint.md`
* `docs/historique.md`
* `agents.md`

Stack retenue :

* Django
* Django REST Framework
* SimpleJWT
* SQLite en developpement
* PostgreSQL en production

Apps retenues :

* `accounts`
* `tickets`
* `scans`
* `dashboard`

L'app `core` ne doit pas etre creee.

## 1. Objectif du plan

Construire le backend par etapes, dans un ordre qui limite les blocages :

1. base Django et configuration.
2. utilisateurs et authentification.
3. modeles metier.
4. API DRF.
5. import CSV.
6. scan QR.
7. statistiques.
8. tests backend.

## 2. Phase 0 - Preparation du projet

Objectif :

* verifier l'etat du repository avant de generer du code.

Actions :

* lire `docs/cdc.md`.
* lire `docs/models.md`.
* lire `docs/endpoint.md`.
* lire `docs/plan.md`.
* lire `docs/historique.md`.
* lire `agents.md`.
* verifier les fichiers existants.
* verifier l'environnement Python.

Livrables :

* aucune modification obligatoire.
* confirmation de l'etat initial.

Validation :

* le perimetre backend est clair.
* les apps a creer sont confirmees.
* DRF et SimpleJWT sont confirmes.

## 3. Phase 1 - Initialisation Django

Objectif :

* creer la base technique du backend.

Actions :

* installer Django.
* installer Django REST Framework.
* installer SimpleJWT.
* creer le projet Django.
* configurer `settings.py`.
* configurer SQLite pour le developpement.
* preparer la configuration PostgreSQL pour la production.
* configurer `INSTALLED_APPS`.
* configurer `REST_FRAMEWORK`.
* configurer SimpleJWT.
* configurer les URLs globales.

Livrables :

* projet Django fonctionnel.
* fichier `manage.py`.
* module de configuration du projet.
* configuration DRF.
* configuration SimpleJWT.

Validation :

* `python manage.py check` passe.
* le serveur Django peut demarrer.

## 4. Phase 2 - Creation des apps

Objectif :

* creer les apps backend retenues.

Actions :

* creer `accounts`.
* creer `tickets`.
* creer `scans`.
* creer `dashboard`.
* ajouter les apps dans `INSTALLED_APPS`.
* creer les fichiers `urls.py` d'app si necessaire.

Livrables :

* apps Django creees.
* structure backend propre.

Validation :

* `python manage.py check` passe.
* aucune app `core` n'existe.

## 5. Phase 3 - Modeles et migrations

Objectif :

* implementer les modeles de donnees.

Ordre recommande :

1. `accounts.User`
2. `tickets.TicketImport`
3. `tickets.Ticket`
4. `scans.ScanHistory`
5. `accounts.UserActivityLog` si retenu

Actions :

* creer le modele utilisateur personnalise.
* configurer `AUTH_USER_MODEL`.
* creer les choix de roles `admin` et `scanner`.
* creer les choix de tickets `standard`, `vip`, `vip_10`.
* creer les choix de statuts `non_utilise`, `utilise`.
* creer les choix de resultats `valide`, `deja_utilise`, `invalide`.
* creer les relations entre modeles.
* ajouter les contraintes d'unicite.
* generer les migrations.
* appliquer les migrations.

Livrables :

* modeles Django.
* migrations initiales.
* base de donnees de developpement initialisee.

Validation :

* `python manage.py makemigrations` fonctionne.
* `python manage.py migrate` fonctionne.
* `python manage.py check` passe.
* les contraintes `numero_ticket` et `code_qr` sont uniques.

## 6. Phase 4 - Authentification et comptes scanners

Objectif :

* mettre en place l'authentification API avec SimpleJWT.

Endpoints concernes :

* `POST /api/v1/auth/login/`
* `POST /api/v1/auth/logout/`
* `POST /api/v1/auth/token/refresh/`
* `GET /api/v1/auth/me/`
* `POST /api/v1/auth/password-reset/request/`
* `POST /api/v1/auth/password-reset/confirm/`
* `GET /api/v1/scanners/`
* `POST /api/v1/scanners/`
* `GET /api/v1/scanners/{id}/`
* `PATCH /api/v1/scanners/{id}/`
* `POST /api/v1/scanners/{id}/activate/`
* `POST /api/v1/scanners/{id}/deactivate/`
* `POST /api/v1/scanners/{id}/send-password-reset/`

Actions :

* creer les serializers `User`.
* creer les serializers d'authentification.
* configurer SimpleJWT.
* creer les permissions `IsAdminRole` et `IsScannerRole` si necessaire.
* creer l'endpoint profil.
* creer la gestion des scanners.
* envoyer le lien de reinitialisation apres creation scanner.
* bloquer les scanners inactifs.

Livrables :

* endpoints d'authentification.
* endpoints de gestion des scanners.
* permissions de base.

Validation :

* un admin peut se connecter.
* un scanner actif peut se connecter apres definition du mot de passe.
* un scanner inactif ne peut pas se connecter.
* un non-admin ne peut pas creer de scanner.

## 7. Phase 5 - API tickets

Objectif :

* implementer la gestion backend des tickets.

Endpoints concernes :

* `GET /api/v1/tickets/`
* `POST /api/v1/tickets/`
* `GET /api/v1/tickets/{id}/`
* `PATCH /api/v1/tickets/{id}/`
* `DELETE /api/v1/tickets/{id}/`
* `POST /api/v1/tickets/bulk-delete/`

Actions :

* creer les serializers `Ticket`.
* creer les vues ou viewsets DRF.
* ajouter les filtres par type, statut, scanner, date, import et numero.
* proteger les endpoints avec permissions admin.
* gerer les doublons `numero_ticket`.
* gerer les doublons `code_qr`.

Livrables :

* API tickets.
* filtres backend.
* suppression simple et multiple.

Validation :

* un admin peut creer un ticket.
* un admin peut filtrer les tickets.
* un admin peut supprimer un ticket.
* un scanner ne peut pas acceder a la liste complete des tickets.

## 8. Phase 6 - Import CSV

Objectif :

* implementer l'import CSV de tickets.

Endpoints concernes :

* `GET /api/v1/ticket-imports/`
* `POST /api/v1/ticket-imports/`
* `GET /api/v1/ticket-imports/{id}/`
* `GET /api/v1/ticket-imports/{id}/tickets/`
* `DELETE /api/v1/ticket-imports/{id}/`
* `DELETE /api/v1/ticket-imports/{id}/tickets/`

Actions :

* creer le serializer `TicketImport`.
* creer le service d'import CSV.
* valider l'extension ou le type du fichier.
* valider les colonnes obligatoires.
* valider les statuts.
* refuser les lignes sans numero.
* refuser les lignes sans code QR.
* detecter les doublons dans le fichier.
* detecter les doublons deja presents en base.
* creer `TicketImport`.
* creer les tickets valides.
* retourner le nombre de lignes importees et rejetees.

Livrables :

* API d'import CSV.
* service de validation CSV.
* rapport d'import.

Validation :

* un CSV valide cree un import et des tickets.
* un CSV invalide retourne les erreurs.
* les doublons sont refuses.
* seul un admin peut importer.

## 9. Phase 7 - Scan QR et historique

Objectif :

* implementer le scan QR cote backend et l'historique.

Endpoints concernes :

* `POST /api/v1/scans/scan/`
* `GET /api/v1/scans/history/`
* `GET /api/v1/scans/history/{id}/`

Actions :

* creer le serializer `ScanHistory`.
* creer le service de scan.
* chercher le ticket par `code_qr`.
* gerer le cas `valide`.
* gerer le cas `deja_utilise`.
* gerer le cas `invalide`.
* creer un historique pour chaque tentative.
* filtrer l'historique selon le role.
* empecher un scanner de voir l'historique des autres.

Livrables :

* endpoint de scan.
* historique complet des tentatives.
* filtres d'historique.

Validation :

* un ticket `non_utilise` devient `utilise`.
* `scanned_at` est renseigne.
* `scanned_by` est renseigne.
* un ticket deja utilise n'est pas modifie.
* un code inexistant cree quand meme un historique.
* un scanner ne voit que ses scans.

## 10. Phase 8 - Endpoints dashboard

Objectif :

* fournir les donnees statistiques backend.

Endpoints concernes :

* `GET /api/v1/dashboard/stats/`
* `GET /api/v1/dashboard/scanner-stats/`
* `GET /api/v1/dashboard/recent-scans/`

Actions :

* compter les tickets par type.
* compter les tickets par statut.
* compter le total des scans.
* compter les scanners actifs.
* lister les derniers scans.
* produire les statistiques du scanner connecte.
* appliquer les permissions par role.

Livrables :

* endpoints statistiques.
* donnees dashboard admin.
* donnees dashboard scanner.

Validation :

* un admin voit les statistiques globales.
* un scanner ne voit pas les statistiques globales admin.
* un scanner voit ses propres statistiques.

## 11. Phase 9 - Logs d'activite optionnels

Objectif :

* tracer les actions importantes si le modele `UserActivityLog` est retenu.

Endpoint concerne :

* `GET /api/v1/activity-logs/`

Actions :

* enregistrer la creation d'un scanner.
* enregistrer la desactivation d'un scanner.
* enregistrer l'import CSV.
* enregistrer les suppressions de tickets.
* enregistrer le renvoi d'email de reinitialisation.

Livrables :

* modele `UserActivityLog` si retenu.
* creation automatique des logs.
* endpoint admin de consultation.

Validation :

* les actions importantes creent des logs.
* seul un admin peut consulter les logs.

## 12. Phase 10 - Tests backend

Objectif :

* securiser le comportement du backend.

Tests prioritaires :

* login JWT admin.
* login JWT scanner.
* refresh JWT.
* scanner inactif bloque.
* creation scanner par admin.
* creation scanner refusee pour scanner.
* creation ticket manuel.
* doublon `numero_ticket`.
* doublon `code_qr`.
* import CSV valide.
* import CSV avec colonne manquante.
* import CSV avec statut invalide.
* import CSV avec doublons.
* scan valide.
* scan deja utilise.
* scan invalide.
* historique admin complet.
* historique scanner limite a ses propres scans.
* statistiques dashboard admin.

Livrables :

* tests unitaires.
* tests API DRF.
* fixtures ou factories si necessaire.

Validation :

* la suite de tests passe.
* les permissions critiques sont couvertes.
* les cas d'erreur documentes sont testes.

## 13. Ordre global recommande

| Ordre | Phase | Resultat attendu |
| --- | --- | --- |
| 0 | Preparation | Documents lus et contexte confirme |
| 1 | Initialisation Django | Projet Django fonctionnel |
| 2 | Apps | Apps creees |
| 3 | Modeles | Base de donnees structuree |
| 4 | Auth | DRF + SimpleJWT operationnels |
| 5 | Tickets | CRUD tickets backend |
| 6 | Imports CSV | Import et validation CSV |
| 7 | Scans | Scan QR et historique |
| 8 | Dashboard | Statistiques backend |
| 9 | Logs optionnels | Audit des actions importantes |
| 10 | Tests | Backend verifie |

## 14. Regle de suivi

Apres chaque phase terminee :

* mettre a jour `docs/historique.md`.
* noter les fichiers crees ou modifies.
* noter les commandes de validation executees.
* noter les tests ajoutes ou restants.
