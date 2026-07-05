# Cahier des charges — Application Django de gestion et scan de tickets

## 1. Présentation du projet

Le projet consiste à développer une application web Django permettant de gérer des tickets d’évènement à partir de fichiers CSV importés.

Le CSV sert uniquement à importer les tickets. Après importation, chaque ligne du CSV est enregistrée en base de données. La gestion des tickets, le scan, la suppression, les statistiques et l’historique se font ensuite depuis la base de données.

## 2. Objectifs

L’application doit permettre de :

* créer des comptes scanners depuis le dashboard administrateur ;
* envoyer un email de réinitialisation de mot de passe après création d’un compte scanner ;
* importer un fichier CSV de tickets ;
* choisir le type des tickets au moment de l’import ;
* enregistrer chaque ligne du CSV comme ticket en base de données ;
* ajouter un ticket manuellement ;
* supprimer un ticket ligne par ligne ;
* supprimer tous les tickets d’un CSV importé ;
* scanner un ticket par QR code ;
* enregistrer le scanner et la date du scan ;
* afficher si un ticket est déjà utilisé avec sa date d’utilisation ;
* consulter l’historique des scans ;
* filtrer les tickets par type, statut, scanner, date ou import CSV.

## 3. Types d’utilisateurs

### Administrateur

L’administrateur peut :

* se connecter au dashboard ;
* créer des comptes scanners ;
* importer un CSV ;
* ajouter un ticket manuellement ;
* supprimer un ticket ;
* supprimer tous les tickets d’un CSV importé ;
* scanner des tickets ;
* consulter tous les tickets ;
* consulter tous les scans ;
* filtrer les tickets et les historiques ;
* désactiver un scanner ;
* renvoyer un email de réinitialisation de mot de passe.

### Scanner

Le scanner peut :

* se connecter après avoir défini son mot de passe ;
* scanner des tickets ;
* voir son propre historique de scan.

Il ne peut pas :

* importer un CSV ;
* créer des utilisateurs ;
* supprimer des tickets ;
* voir les données d’administration complètes.

## 4. Authentification

L’administrateur crée un scanner avec :

* nom ;
* prénom ;
* email.

Après création, le scanner reçoit automatiquement un email contenant un lien pour définir ou réinitialiser son mot de passe.

Le scanner ne reçoit donc pas de mot de passe en clair.

## 5. Format du CSV initial

Le CSV importé doit respecter ce format :

```csv
numero_ticket,code_qr,statut
TICKET-000001,TICKET-000001|UQnWjyidmWhs-ulQzUok!u&YIH&@uyb1M_ttiQ7k!m$qYH8u1$,non_utilise
TICKET-000002,TICKET-000002|I1DykKfGVLFDYPuWCXy1hgvnuY$mAQ*tc$fRFfx9T2oJqV-DoL,non_utilise
```

Colonnes obligatoires :

* `numero_ticket`
* `code_qr`
* `statut`

Statuts acceptés :

* `non_utilise`
* `utilise`

## 6. Types de tickets

Lors de l’import CSV, l’administrateur doit sélectionner le type des tickets importés.

Types disponibles :

* `standard`
* `vip`
* `vip_10`

Tous les tickets contenus dans le CSV importé auront le même type sélectionné.

## 7. Stockage en base de données

Le CSV ne sera pas utilisé comme stockage permanent.

Après importation :

```txt
CSV uploadé
↓
Lecture par Django
↓
Validation des lignes
↓
Création d’un enregistrement d’import
↓
Création des tickets en base de données
```

## 8. Modèles Django recommandés

### User

Utilisateur Django personnalisé ou utilisateur Django standard.

Champs utiles :

* email ;
* nom ;
* prénom ;
* rôle ;
* actif ;
* date de création.

Rôles :

* `admin`
* `scanner`

### TicketImport

Représente un CSV importé.

Champs :

* nom du fichier ;
* type de ticket ;
* importé par ;
* nombre de tickets ;
* nombre de tickets valides ;
* nombre de tickets rejetés ;
* date d’importation.

### Ticket

Représente chaque ligne du CSV.

Champs :

* numéro du ticket ;
* code QR ;
* type du ticket ;
* statut ;
* import CSV lié ;
* date de scan ;
* scanner ;
* créé par ;
* date de création ;
* date de modification.

### ScanHistory

Représente chaque tentative de scan.

Champs :

* ticket lié, si trouvé ;
* code QR scanné ;
* résultat ;
* message ;
* scanner ;
* date du scan.

Résultats possibles :

* `valide`
* `deja_utilise`
* `invalide`

## 9. Importation CSV

L’administrateur doit pouvoir importer un CSV depuis le dashboard.

Formulaire d’import :

* fichier CSV ;
* type de ticket : standard, vip ou vip_10.

Règles de validation :

* vérifier que le fichier est bien un CSV ;
* vérifier la présence des colonnes obligatoires ;
* vérifier que chaque statut est valide ;
* refuser les lignes sans numéro de ticket ;
* refuser les lignes sans code QR ;
* empêcher les doublons de numéro de ticket ;
* empêcher les doublons de code QR ;
* afficher le nombre de lignes importées ;
* afficher le nombre de lignes rejetées.

## 10. Ajout manuel de ticket

L’administrateur peut ajouter un ticket manuellement avec :

* numéro du ticket ;
* code QR ;
* type du ticket ;
* statut initial.

Le ticket ajouté manuellement n’est pas forcément lié à un import CSV.

## 11. Suppression des tickets

L’administrateur peut supprimer :

* un ticket précis ;
* plusieurs tickets sélectionnés ;
* tous les tickets liés à un CSV importé ;
* un import CSV complet avec tous ses tickets.

Quand un import CSV est supprimé, tous les tickets liés à cet import doivent être supprimés aussi.

## 12. Règles de scan

Lorsqu’un utilisateur scanne un QR code :

1. Django reçoit le code QR ;
2. Django cherche le ticket en base de données ;
3. Django vérifie le statut ;
4. Django enregistre la tentative dans l’historique ;
5. Django retourne un message clair.

### Ticket valide

Si le ticket existe et que son statut est `non_utilise` :

* le ticket est accepté ;
* son statut devient `utilise` ;
* la date de scan est enregistrée ;
* le scanner est enregistré ;
* une ligne est ajoutée dans l’historique.

Message :

```txt
Ticket valide.
```

### Ticket déjà utilisé

Si le ticket existe et que son statut est `utilise` :

```txt
Ticket déjà utilisé.
Date d’utilisation : 2026-07-04 15:30:20
Scanné par : scanner@email.com
```

Une tentative doit quand même être enregistrée dans l’historique.

### Ticket invalide

Si aucun ticket ne correspond au QR code :

```txt
Ticket invalide ou inexistant.
```

Une tentative doit aussi être enregistrée dans l’historique.

## 13. Historique des scans

L’application doit garder toutes les tentatives de scan :

* tickets valides ;
* tickets déjà utilisés ;
* tickets inexistants.

L’historique doit afficher :

* numéro du ticket si disponible ;
* code QR scanné ;
* résultat ;
* message ;
* scanner ;
* date du scan.

## 14. Dashboard administrateur

Le dashboard doit afficher :

* nombre total de tickets ;
* nombre de tickets standard ;
* nombre de tickets VIP ;
* nombre de tickets VIP 10 ;
* nombre de tickets utilisés ;
* nombre de tickets non utilisés ;
* nombre total de scans ;
* nombre de scanners actifs.

## 15. Pages administrateur

Pages recommandées :

```txt
/admin-dashboard/
/admin-dashboard/scanners/
/admin-dashboard/scanners/create/
/admin-dashboard/tickets/
/admin-dashboard/tickets/import/
/admin-dashboard/tickets/create/
/admin-dashboard/tickets/scanned/
/admin-dashboard/tickets/unscanned/
/admin-dashboard/imports/
/admin-dashboard/imports/<id>/
/admin-dashboard/scans/history/
```

## 16. Pages scanner

Pages recommandées :

```txt
/scanner/dashboard/
/scanner/scan/
/scanner/history/
```

## 17. Filtres nécessaires

L’administrateur doit pouvoir filtrer :

* par type de ticket ;
* par statut ;
* par scanner ;
* par date de scan ;
* par CSV importé ;
* par numéro de ticket ;
* par résultat de scan.

Le scanner doit pouvoir filtrer son historique par :

* date ;
* résultat ;
* type de ticket.

## 18. Sécurité

L’application doit garantir que :

* seuls les utilisateurs connectés peuvent scanner ;
* seuls les administrateurs peuvent importer un CSV ;
* seuls les administrateurs peuvent supprimer des tickets ;
* seuls les administrateurs peuvent créer des scanners ;
* un scanner ne voit que son propre historique ;
* les mots de passe ne sont jamais envoyés par email ;
* les liens de réinitialisation expirent après une durée définie ;
* les actions importantes sont enregistrées.

## 19. Contraintes techniques

Technologies recommandées :

* Python ;
* Django ;
* Django Auth ;
* SQLite en développement ;
* PostgreSQL en production ;
* Bootstrap ou Tailwind CSS ;
* JavaScript pour le scan QR ;
* bibliothèque HTML5 QR scanner côté frontend.

## 20. Règles importantes de base de données

Contraintes recommandées :

* `numero_ticket` unique ;
* `code_qr` unique ;
* `type_ticket` limité à standard, vip, vip_10 ;
* `statut` limité à non_utilise, utilise ;
* suppression en cascade des tickets liés à un import CSV.

## 21. Résultat attendu

À la fin du projet, l’application doit permettre de gérer entièrement les tickets depuis une interface sécurisée.

Le CSV sert uniquement à importer les tickets. Les tickets sont ensuite enregistrés en base de données, scannés, filtrés, supprimés et suivis depuis Django.
