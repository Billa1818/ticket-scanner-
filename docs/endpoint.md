# Liste des endpoints par app

Ce document decrit les endpoints a creer pour l'application Django de gestion et scan de tickets.

Le plan d'implementation backend est decrit dans `docs/plan.md`.

Il est base sur les modeles definis dans `docs/models.md` :

* `accounts.User`
* `accounts.UserActivityLog`
* `tickets.TicketImport`
* `tickets.Ticket`
* `scans.ScanHistory`

Convention proposee :

* prefixe API : `/api/v1`
* format par defaut : JSON
* upload CSV : `multipart/form-data`
* framework API : Django REST Framework
* authentification : SimpleJWT
* roles : `admin`, `scanner`

## 1. Reponses communes

### Format de succes

```json
{
  "success": true,
  "message": "Operation reussie.",
  "data": {}
}
```

### Format d'erreur

```json
{
  "success": false,
  "message": "Une erreur est survenue.",
  "errors": {}
}
```

### Codes HTTP communs

| Code | Signification |
| --- | --- |
| `200` | Requete reussie |
| `201` | Ressource creee |
| `204` | Suppression reussie sans contenu |
| `400` | Payload invalide |
| `401` | Utilisateur non connecte |
| `403` | Permission refusee |
| `404` | Ressource introuvable |
| `409` | Conflit ou doublon |
| `422` | Erreur de validation metier |
| `500` | Erreur serveur |

## 2. App `accounts`

Endpoints pour l'authentification, les utilisateurs et les scanners.

### `POST /api/v1/auth/login/`

Connexion d'un utilisateur.

Roles autorises :

* public

Payload :

```json
{
  "email": "scanner@email.com",
  "password": "mot_de_passe"
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Connexion reussie.",
  "data": {
    "access": "jwt_access_token",
    "refresh": "jwt_refresh_token",
    "user": {
      "id": 1,
      "email": "scanner@email.com",
      "first_name": "Jean",
      "last_name": "Dupont",
      "role": "scanner",
      "is_active": true
    }
  }
}
```

Erreurs possibles :

* `400` : email ou mot de passe manquant.
* `401` : identifiants invalides.
* `403` : compte desactive.

### `POST /api/v1/auth/logout/`

Deconnexion de l'utilisateur.

Roles autorises :

* admin
* scanner

Payload :

```json
{
  "refresh": "jwt_refresh_token"
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Deconnexion reussie.",
  "data": null
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `400` : token manquant ou invalide.

### `POST /api/v1/auth/token/refresh/`

Renouvellement du token d'acces.

Roles autorises :

* admin
* scanner

Payload :

```json
{
  "refresh": "jwt_refresh_token"
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Token renouvele.",
  "data": {
    "access": "new_jwt_access_token",
    "refresh": "new_jwt_refresh_token"
  }
}
```

Note :

* comme la rotation des refresh tokens est active, l'API retourne aussi le nouveau `refresh`.

Erreurs possibles :

* `400` : token manquant.
* `401` : token expire ou invalide.

### `GET /api/v1/auth/me/`

Recuperation du profil de l'utilisateur connecte.

Roles autorises :

* admin
* scanner

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Profil recupere.",
  "data": {
    "id": 1,
    "email": "admin@email.com",
    "first_name": "Admin",
    "last_name": "Principal",
    "role": "admin",
    "is_active": true,
    "date_joined": "2026-07-04T12:00:00Z"
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.

### `POST /api/v1/auth/password/change/`

Modification du mot de passe pour un utilisateur connecte.

Roles autorises :

* admin
* scanner

Payload :

```json
{
  "old_password": "ancien_mot_de_passe",
  "new_password": "nouveau_mot_de_passe"
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Mot de passe modifie avec succes.",
  "data": null
}
```

Erreurs possibles :

* `400` : ancien mot de passe incorrect.
* `400` : nouveau mot de passe invalide (trop court, etc.).
* `401` : utilisateur non connecte.

### `POST /api/v1/auth/password-reset/request/`

Demande d'email de reinitialisation de mot de passe.

Roles autorises :

* public

Payload :

```json
{
  "email": "scanner@email.com"
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Si ce compte existe, un email de reinitialisation a ete envoye.",
  "data": null
}
```

Erreurs possibles :

* `400` : email manquant ou format email invalide.

Note :

* pour eviter de reveler les emails existants, la reponse de succes reste identique meme si l'email n'existe pas.

### `POST /api/v1/auth/password-reset/confirm/`

Definition ou reinitialisation du mot de passe avec le lien recu par email.

Roles autorises :

* public

Payload :

```json
{
  "uid": "encoded_user_id",
  "token": "reset_token",
  "password": "nouveau_mot_de_passe",
  "password_confirm": "nouveau_mot_de_passe"
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Mot de passe defini avec succes.",
  "data": null
}
```

Erreurs possibles :

* `400` : champs manquants.
* `400` : les mots de passe ne correspondent pas.
* `400` : mot de passe trop faible.
* `401` : token invalide ou expire.
* `404` : utilisateur introuvable.

### `GET /api/v1/scanners/`

Liste des comptes scanners.

Roles autorises :

* admin

Query params :

```txt
?search=jean&is_active=true&page=1&page_size=20
```

Succes `200` :

```json
{
  "success": true,
  "message": "Scanners recuperes.",
  "data": {
    "count": 1,
    "results": [
      {
        "id": 2,
        "email": "scanner@email.com",
        "first_name": "Jean",
        "last_name": "Dupont",
        "role": "scanner",
        "is_active": true,
        "date_joined": "2026-07-04T12:00:00Z"
      }
    ]
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.

### `POST /api/v1/scanners/`

Creation d'un compte scanner par un administrateur.

Roles autorises :

* admin

Payload :

```json
{
  "email": "scanner@email.com",
  "first_name": "Jean",
  "last_name": "Dupont"
}
```

Succes `201` :

```json
{
  "success": true,
  "message": "Scanner cree. Un email de reinitialisation a ete envoye.",
  "data": {
    "id": 2,
    "email": "scanner@email.com",
    "first_name": "Jean",
    "last_name": "Dupont",
    "role": "scanner",
    "is_active": true
  }
}
```

Erreurs possibles :

* `400` : email, prenom ou nom manquant.
* `400` : format email invalide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `409` : email deja utilise.
* `500` : erreur lors de l'envoi de l'email.

### `GET /api/v1/scanners/{id}/`

Detail d'un scanner.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Scanner recupere.",
  "data": {
    "id": 2,
    "email": "scanner@email.com",
    "first_name": "Jean",
    "last_name": "Dupont",
    "role": "scanner",
    "is_active": true,
    "date_joined": "2026-07-04T12:00:00Z"
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : scanner introuvable.

### `PATCH /api/v1/scanners/{id}/`

Modification d'un scanner.

Roles autorises :

* admin

Payload :

```json
{
  "first_name": "Jean",
  "last_name": "Dupont",
  "is_active": true
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Scanner modifie.",
  "data": {
    "id": 2,
    "email": "scanner@email.com",
    "first_name": "Jean",
    "last_name": "Dupont",
    "role": "scanner",
    "is_active": true
  }
}
```

Erreurs possibles :

* `400` : donnees invalides.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : scanner introuvable.

### `POST /api/v1/scanners/{id}/deactivate/`

Desactivation d'un scanner.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Scanner desactive.",
  "data": {
    "id": 2,
    "is_active": false
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : scanner introuvable.
* `409` : scanner deja desactive.

### `POST /api/v1/scanners/{id}/activate/`

Activation d'un scanner.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Scanner active.",
  "data": {
    "id": 2,
    "is_active": true
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : scanner introuvable.
* `409` : scanner deja actif.

### `POST /api/v1/scanners/{id}/send-password-reset/`

Renvoi d'un email de reinitialisation de mot de passe.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Email de reinitialisation envoye.",
  "data": {
    "scanner_id": 2,
    "email": "scanner@email.com"
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : scanner introuvable.
* `422` : le compte n'est pas un scanner.
* `500` : erreur lors de l'envoi de l'email.

## 3. App `tickets`

Endpoints pour les imports CSV, les tickets et la suppression.

### `GET /api/v1/tickets/`

Liste des tickets avec filtres.

Roles autorises :

* admin

Query params :

```txt
?ticket_type=vip&status=non_utilise&scanner=2&import_batch=5&numero_ticket=TICKET-000001&scanned_at_from=2026-07-01&scanned_at_to=2026-07-04
```

Note :

* cet endpoint retourne tous les tickets correspondant aux filtres, sans pagination.

Succes `200` :

```json
{
  "success": true,
  "message": "Tickets recuperes.",
  "data": {
    "count": 1,
    "results": [
      {
        "id": 10,
        "numero_ticket": "TICKET-000001",
        "code_qr": "TICKET-000001|secret",
        "ticket_type": "vip",
        "status": "non_utilise",
        "import_batch": 5,
        "scanned_at": null,
        "scanned_by": null,
        "created_by": {
          "id": 1,
          "email": "admin@email.com"
        },
        "created_at": "2026-07-04T12:00:00Z",
        "updated_at": "2026-07-04T12:00:00Z"
      }
    ]
  }
}
```

Erreurs possibles :

* `400` : valeur de filtre invalide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.

### `POST /api/v1/tickets/`

Ajout manuel d'un ticket.

Roles autorises :

* admin

Payload :

```json
{
  "numero_ticket": "TICKET-000003",
  "code_qr": "TICKET-000003|secret",
  "ticket_type": "standard",
  "status": "non_utilise"
}
```

Succes `201` :

```json
{
  "success": true,
  "message": "Ticket cree.",
  "data": {
    "id": 11,
    "numero_ticket": "TICKET-000003",
    "code_qr": "TICKET-000003|secret",
    "ticket_type": "standard",
    "status": "non_utilise",
    "import_batch": null,
    "scanned_at": null,
    "scanned_by": null,
    "created_by": {
      "id": 1,
      "email": "admin@email.com"
    }
  }
}
```

Erreurs possibles :

* `400` : champs obligatoires manquants.
* `400` : `ticket_type` invalide.
* `400` : `status` invalide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `409` : `numero_ticket` deja utilise.
* `409` : `code_qr` deja utilise.

### `GET /api/v1/tickets/{id}/`

Detail d'un ticket.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Ticket recupere.",
  "data": {
    "id": 10,
    "numero_ticket": "TICKET-000001",
    "code_qr": "TICKET-000001|secret",
    "ticket_type": "vip",
    "status": "utilise",
    "import_batch": 5,
    "scanned_at": "2026-07-04T15:30:20Z",
    "scanned_by": {
      "id": 2,
      "email": "scanner@email.com"
    },
    "created_by": {
      "id": 1,
      "email": "admin@email.com"
    },
    "created_at": "2026-07-04T12:00:00Z",
    "updated_at": "2026-07-04T15:30:20Z"
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : ticket introuvable.

### `PATCH /api/v1/tickets/{id}/`

Modification d'un ticket.

Roles autorises :

* admin

Payload :

```json
{
  "ticket_type": "vip_10",
  "status": "non_utilise"
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Ticket modifie.",
  "data": {
    "id": 10,
    "numero_ticket": "TICKET-000001",
    "code_qr": "TICKET-000001|secret",
    "ticket_type": "vip_10",
    "status": "non_utilise"
  }
}
```

Erreurs possibles :

* `400` : donnees invalides.
* `400` : `ticket_type` invalide.
* `400` : `status` invalide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : ticket introuvable.
* `409` : nouveau numero ou code QR deja utilise.

### `DELETE /api/v1/tickets/{id}/`

Suppression d'un ticket.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `204` :

```json
null
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : ticket introuvable.

### `POST /api/v1/tickets/bulk-delete/`

Suppression de plusieurs tickets selectionnes.

Roles autorises :

* admin

Payload :

```json
{
  "ids": [10, 11, 12]
}
```

Succes `200` :

```json
{
  "success": true,
  "message": "Tickets supprimes.",
  "data": {
    "deleted_count": 3
  }
}
```

Erreurs possibles :

* `400` : liste `ids` manquante ou vide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : aucun ticket trouve.

### `GET /api/v1/ticket-imports/`

Liste des imports CSV.

Roles autorises :

* admin

Query params :

```txt
?ticket_type=standard&created_at_from=2026-07-01&created_at_to=2026-07-04&page=1&page_size=20
```

Succes `200` :

```json
{
  "success": true,
  "message": "Imports recuperes.",
  "data": {
    "count": 1,
    "results": [
      {
        "id": 5,
        "file_name": "tickets.csv",
        "ticket_type": "standard",
        "imported_by": {
          "id": 1,
          "email": "admin@email.com"
        },
        "total_rows": 100,
        "valid_rows": 98,
        "rejected_rows": 2,
        "created_at": "2026-07-04T12:00:00Z"
      }
    ]
  }
}
```

Erreurs possibles :

* `400` : filtre invalide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.

### `POST /api/v1/ticket-imports/`

Import d'un fichier CSV de tickets.

Roles autorises :

* admin

Payload `multipart/form-data` :

```txt
file=tickets.csv
ticket_type=standard
```

Colonnes CSV attendues :

```csv
numero_ticket,code_qr,statut
TICKET-000001,TICKET-000001|secret,non_utilise
```

Succes `201` :

```json
{
  "success": true,
  "message": "Import CSV termine.",
  "data": {
    "id": 5,
    "file_name": "tickets.csv",
    "ticket_type": "standard",
    "imported_by": {
      "id": 1,
      "email": "admin@email.com"
    },
    "total_rows": 100,
    "valid_rows": 98,
    "rejected_rows": 2,
    "created_at": "2026-07-04T12:00:00Z",
    "errors": [
      {
        "line": 4,
        "message": "Code QR manquant."
      },
      {
        "line": 8,
        "message": "Numero de ticket deja utilise."
      }
    ]
  }
}
```

Erreurs possibles :

* `400` : fichier manquant.
* `400` : `ticket_type` manquant ou invalide.
* `400` : fichier non CSV.
* `400` : colonnes obligatoires manquantes.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `422` : fichier vide ou aucune ligne valide.

Note :

* les erreurs de ligne, y compris les doublons dans le fichier ou deja presents en base, sont retournees dans `errors` avec un succes `201` si au moins une ligne valide peut etre importee.

### `GET /api/v1/ticket-imports/{id}/`

Detail d'un import CSV.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Import recupere.",
  "data": {
    "id": 5,
    "file_name": "tickets.csv",
    "ticket_type": "standard",
    "imported_by": {
      "id": 1,
      "email": "admin@email.com"
    },
    "total_rows": 100,
    "valid_rows": 98,
    "rejected_rows": 2,
    "created_at": "2026-07-04T12:00:00Z"
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : import introuvable.

### `GET /api/v1/ticket-imports/{id}/tickets/`

Liste des tickets lies a un import CSV.

Roles autorises :

* admin

Query params :

```txt
?status=non_utilise&page=1&page_size=20
```

Succes `200` :

```json
{
  "success": true,
  "message": "Tickets de l'import recuperes.",
  "data": {
    "import_id": 5,
    "count": 1,
    "results": [
      {
        "id": 10,
        "numero_ticket": "TICKET-000001",
        "code_qr": "TICKET-000001|secret",
        "ticket_type": "standard",
        "status": "non_utilise"
      }
    ]
  }
}
```

Erreurs possibles :

* `400` : filtre invalide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : import introuvable.

### `DELETE /api/v1/ticket-imports/{id}/`

Suppression d'un import CSV et de tous ses tickets lies.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Import et tickets lies supprimes.",
  "data": {
    "import_id": 5,
    "deleted_tickets": 98
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : import introuvable.

### `DELETE /api/v1/ticket-imports/{id}/tickets/`

Suppression de tous les tickets lies a un import, sans supprimer l'enregistrement d'import.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Tickets de l'import supprimes.",
  "data": {
    "import_id": 5,
    "deleted_tickets": 98
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.
* `404` : import introuvable.
* `409` : aucun ticket lie a cet import.

## 4. App `scans`

Endpoints pour scanner les QR codes et consulter les historiques.

### `POST /api/v1/scans/scan/`

Scan d'un ticket par QR code.

Roles autorises :

* admin
* scanner

Payload :

```json
{
  "code_qr": "TICKET-000001|secret"
}
```

Succes `200` pour ticket valide :

```json
{
  "success": true,
  "message": "Ticket valide.",
  "data": {
    "result": "valide",
    "ticket": {
      "id": 10,
      "numero_ticket": "TICKET-000001",
      "ticket_type": "standard",
      "status": "utilise",
      "scanned_at": "2026-07-04T15:30:20Z",
      "scanned_by": {
        "id": 2,
        "email": "scanner@email.com"
      }
    },
    "history_id": 50
  }
}
```

Succes `200` pour ticket deja utilise :

```json
{
  "success": true,
  "message": "Ticket deja utilise.",
  "data": {
    "result": "deja_utilise",
    "ticket": {
      "id": 10,
      "numero_ticket": "TICKET-000001",
      "ticket_type": "standard",
      "status": "utilise",
      "scanned_at": "2026-07-04T15:30:20Z",
      "scanned_by": {
        "id": 2,
        "email": "scanner@email.com"
      }
    },
    "history_id": 51
  }
}
```

Succes `200` pour ticket invalide :

```json
{
  "success": true,
  "message": "Ticket invalide ou inexistant.",
  "data": {
    "result": "invalide",
    "ticket": null,
    "history_id": 52
  }
}
```

Erreurs possibles :

* `400` : `code_qr` manquant.
* `401` : utilisateur non connecte.
* `401` : token invalide ou utilisateur desactive.
* `403` : compte scanner desactive.
* `500` : erreur lors de l'enregistrement du scan.

Note :

* les cas `deja_utilise` et `invalide` sont des reponses metier normales, donc elles peuvent retourner `200`.
* chaque tentative doit creer une ligne dans `ScanHistory`.

### `GET /api/v1/scans/history/`

Historique des scans.

Roles autorises :

* admin : voit tout l'historique.
* scanner : voit uniquement son propre historique.

Query params :

```txt
?result=valide&ticket_type=standard&scanner=2&date_from=2026-07-01&date_to=2026-07-04&page=1&page_size=20
```

Succes `200` :

```json
{
  "success": true,
  "message": "Historique recupere.",
  "data": {
    "count": 1,
    "results": [
      {
        "id": 50,
        "ticket": {
          "id": 10,
          "numero_ticket": "TICKET-000001",
          "ticket_type": "standard"
        },
        "scanned_code": "TICKET-000001|secret",
        "result": "valide",
        "message": "Ticket valide.",
        "scanner": {
          "id": 2,
          "email": "scanner@email.com"
        },
        "created_at": "2026-07-04T15:30:20Z"
      }
    ]
  }
}
```

Erreurs possibles :

* `400` : valeur de filtre invalide.
* `401` : utilisateur non connecte.
* `401` : token invalide ou utilisateur desactive.
* `403` : scanner essaye de filtrer sur un autre scanner.

### `GET /api/v1/scans/history/{id}/`

Detail d'une tentative de scan.

Roles autorises :

* admin : peut voir tous les details.
* scanner : peut voir seulement ses propres scans.

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Scan recupere.",
  "data": {
    "id": 50,
    "ticket": {
      "id": 10,
      "numero_ticket": "TICKET-000001",
      "ticket_type": "standard",
      "status": "utilise"
    },
    "scanned_code": "TICKET-000001|secret",
    "result": "valide",
    "message": "Ticket valide.",
    "scanner": {
      "id": 2,
      "email": "scanner@email.com"
    },
    "created_at": "2026-07-04T15:30:20Z"
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `401` : token invalide ou utilisateur desactive.
* `404` : historique introuvable ou non accessible au scanner connecte.

## 5. App `dashboard`

Endpoints pour les statistiques et les donnees du dashboard.

### `GET /api/v1/dashboard/stats/`

Statistiques globales du dashboard administrateur.

Roles autorises :

* admin

Payload :

```json
null
```

Succes `200` :

```json
{
  "success": true,
  "message": "Statistiques recuperees.",
  "data": {
    "tickets_total": 100,
    "tickets_standard": 70,
    "tickets_vip": 20,
    "tickets_vip_10": 10,
    "tickets_used": 35,
    "tickets_unused": 65,
    "scans_total": 42,
    "active_scanners": 4
  }
}
```

Erreurs possibles :

* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.

### `GET /api/v1/dashboard/scanner-stats/`

Statistiques de l'utilisateur connecte pour ses propres scans.

Roles autorises :

* scanner
* admin

Query params :

```txt
?date_from=2026-07-01&date_to=2026-07-04
```

Succes `200` :

```json
{
  "success": true,
  "message": "Statistiques scanner recuperees.",
  "data": {
    "scanner_id": 2,
    "scans_total": 12,
    "scans_valid": 8,
    "scans_already_used": 3,
    "scans_invalid": 1
  }
}
```

Erreurs possibles :

* `400` : date invalide.
* `401` : utilisateur non connecte.
* `401` : token invalide ou utilisateur desactive.
* `403` : compte scanner desactive.

Note :

* si l'utilisateur connecte est un administrateur, l'endpoint retourne ses propres scans, pas ceux de tous les scanners.

### `GET /api/v1/dashboard/recent-scans/`

Dernieres tentatives de scan pour le dashboard admin.

Roles autorises :

* admin

Query params :

```txt
?limit=10
```

Contraintes :

* `limit` doit etre un entier entre 1 et 100.

Succes `200` :

```json
{
  "success": true,
  "message": "Derniers scans recuperes.",
  "data": [
    {
      "id": 50,
      "result": "valide",
      "message": "Ticket valide.",
      "scanner": "scanner@email.com",
      "numero_ticket": "TICKET-000001",
      "created_at": "2026-07-04T15:30:20Z"
    }
  ]
}
```

Erreurs possibles :

* `400` : `limit` invalide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.

## 6. App `accounts` optionnelle : logs d'activite

Ces endpoints sont utiles si le modele `UserActivityLog` est retenu.

### `GET /api/v1/activity-logs/`

Liste des actions importantes.

Roles autorises :

* admin

Query params :

```txt
?user=1&action=import_csv&date_from=2026-07-01&date_to=2026-07-04&page=1&page_size=20
```

Succes `200` :

```json
{
  "success": true,
  "message": "Logs recuperes.",
  "data": {
    "count": 1,
    "results": [
      {
        "id": 1,
        "user": {
          "id": 1,
          "email": "admin@email.com"
        },
        "action": "import_csv",
        "message": "Import CSV tickets.csv : 98 tickets crees, 2 lignes rejetees.",
        "created_at": "2026-07-04T12:00:00Z"
      }
    ]
  }
}
```

Erreurs possibles :

* `400` : filtre invalide.
* `401` : utilisateur non connecte.
* `403` : utilisateur non admin.

## 7. Resume des endpoints

| App | Methode | Endpoint | Role |
| --- | --- | --- | --- |
| `accounts` | `POST` | `/api/v1/auth/login/` | public |
| `accounts` | `POST` | `/api/v1/auth/logout/` | admin, scanner |
| `accounts` | `POST` | `/api/v1/auth/token/refresh/` | admin, scanner |
| `accounts` | `GET` | `/api/v1/auth/me/` | admin, scanner |
| `accounts` | `POST` | `/api/v1/auth/password-reset/request/` | public |
| `accounts` | `POST` | `/api/v1/auth/password-reset/confirm/` | public |
| `accounts` | `GET` | `/api/v1/scanners/` | admin |
| `accounts` | `POST` | `/api/v1/scanners/` | admin |
| `accounts` | `GET` | `/api/v1/scanners/{id}/` | admin |
| `accounts` | `PATCH` | `/api/v1/scanners/{id}/` | admin |
| `accounts` | `POST` | `/api/v1/scanners/{id}/deactivate/` | admin |
| `accounts` | `POST` | `/api/v1/scanners/{id}/activate/` | admin |
| `accounts` | `POST` | `/api/v1/scanners/{id}/send-password-reset/` | admin |
| `tickets` | `GET` | `/api/v1/tickets/` | admin |
| `tickets` | `POST` | `/api/v1/tickets/` | admin |
| `tickets` | `GET` | `/api/v1/tickets/{id}/` | admin |
| `tickets` | `PATCH` | `/api/v1/tickets/{id}/` | admin |
| `tickets` | `DELETE` | `/api/v1/tickets/{id}/` | admin |
| `tickets` | `POST` | `/api/v1/tickets/bulk-delete/` | admin |
| `tickets` | `GET` | `/api/v1/ticket-imports/` | admin |
| `tickets` | `POST` | `/api/v1/ticket-imports/` | admin |
| `tickets` | `GET` | `/api/v1/ticket-imports/{id}/` | admin |
| `tickets` | `GET` | `/api/v1/ticket-imports/{id}/tickets/` | admin |
| `tickets` | `DELETE` | `/api/v1/ticket-imports/{id}/` | admin |
| `tickets` | `DELETE` | `/api/v1/ticket-imports/{id}/tickets/` | admin |
| `scans` | `POST` | `/api/v1/scans/scan/` | admin, scanner |
| `scans` | `GET` | `/api/v1/scans/history/` | admin, scanner |
| `scans` | `GET` | `/api/v1/scans/history/{id}/` | admin, scanner |
| `dashboard` | `GET` | `/api/v1/dashboard/stats/` | admin |
| `dashboard` | `GET` | `/api/v1/dashboard/scanner-stats/` | admin, scanner |
| `dashboard` | `GET` | `/api/v1/dashboard/recent-scans/` | admin |
| `accounts` | `GET` | `/api/v1/activity-logs/` | admin |
