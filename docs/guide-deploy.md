# Guide de Déploiement : PythonAnywhere (Backend API)

Ce guide détaille les étapes pour déployer le backend Django (API) du projet sur la plateforme **PythonAnywhere**.

## Prérequis

1. Avoir un compte sur [PythonAnywhere](https://www.pythonanywhere.com/).
2. Avoir le code du projet hébergé sur un dépôt distant (GitHub, GitLab, etc.) pour faciliter la copie du code, ou être prêt à l'importer via un fichier ZIP.
3. Avoir généré un fichier `requirements.txt` à la racine de votre projet backend (si ce n'est pas fait, lancez `pip freeze > requirements.txt` en local).

---

## 1. Récupérer le code sur PythonAnywhere

1. Connectez-vous à votre compte PythonAnywhere.
2. Allez dans l'onglet **Consoles** et ouvrez une nouvelle console **Bash**.
3. Clonez votre dépôt (remplacez l'URL par la vôtre) :
   ```bash
   git clone https://github.com/votre-utilisateur/ticket-qr-generator.git
   ```
4. Placez-vous dans le dossier du backend :
   ```bash
   cd ticket-qr-generator/ticket-qr-scanner
   ```

---

## 2. Configurer l'Environnement Virtuel

Toujours dans la console Bash, créez un environnement virtuel (remplacez `3.10` par la version de Python souhaitée, ex: `3.9`, `3.10`) :

```bash
mkvirtualenv --python=/usr/bin/python3.10 venv_ticket_qr
```
*(Si la commande `mkvirtualenv` ne fonctionne pas, utilisez la méthode classique : `python3 -m venv .venv` puis `source .venv/bin/activate`)*

Installez ensuite les dépendances :
```bash
pip install -r requirements.txt
```

---

## 3. Configurer les Variables d'Environnement

Dans PythonAnywhere, le plus simple est de créer un fichier `.env` à la racine de votre dossier backend (`ticket-qr-scanner`).

Créez le fichier `.env` via la console :
```bash
nano .env
```

Ajoutez vos variables de production :
```ini
DJANGO_DEBUG=False
SECRET_KEY="votre_cle_secrete_hyper_securisee_et_aleatoire"
DJANGO_ALLOWED_HOSTS=votre_pseudo.pythonanywhere.com
CORS_ALLOWED_ORIGINS=https://votre-domaine-frontend.com
FRONTEND_BASE_URL=https://votre-domaine-frontend.com

# Base de données (Laissez SQLite si vous n'avez pas de base PostgreSQL externe, 
# PythonAnywhere propose MySQL par défaut, SQLite fonctionne très bien pour un petit volume).
DB_ENGINE=sqlite
```
*(Sauvegardez avec `Ctrl+O`, `Entrée`, puis quittez avec `Ctrl+X`)*

---

## 4. Préparer la Base de Données et Fichiers Statiques

Toujours dans la console Bash, appliquez les migrations et collectez les fichiers statiques (pour l'interface d'administration Django ou DRF) :

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser  # Créez votre compte Admin
```

---

## 5. Configurer l'Application Web sur PythonAnywhere

1. Allez dans l'onglet **Web** de PythonAnywhere.
2. Cliquez sur **Add a new web app**.
3. Cliquez sur **Next**, puis sélectionnez **Manual configuration (including virtualenvs)**.
4. Sélectionnez la **même version de Python** que celle utilisée pour votre environnement virtuel (ex: Python 3.10).
5. Cliquez sur **Next** pour valider.

### Configurer les chemins :

Une fois sur la page de configuration de la Web App, descendez à la section **Virtualenv** :
* Entrez le nom ou le chemin de votre environnement virtuel : `venv_ticket_qr` (ou `/home/votre_pseudo/.virtualenvs/venv_ticket_qr`).

Descendez à la section **Code** :
* **Source code:** `/home/votre_pseudo/ticket-qr-generator/ticket-qr-scanner`
* **Working directory:** `/home/votre_pseudo/ticket-qr-generator/ticket-qr-scanner`

### Fichiers Statiques (Optionnel mais recommandé) :

Descendez à la section **Static files** et ajoutez une route :
* **URL:** `/static/`
* **Directory:** `/home/votre_pseudo/ticket-qr-generator/ticket-qr-scanner/static`

---

## 6. Configurer le fichier WSGI

C'est l'étape la plus importante pour que PythonAnywhere trouve votre projet Django.

1. Dans l'onglet **Web**, cherchez la section **Code** et cliquez sur le lien sous **WSGI configuration file** (il ressemble à `/var/www/votre_pseudo_pythonanywhere_com_wsgi.py`).
2. Supprimez tout le contenu existant de ce fichier.
3. Collez la configuration suivante (en modifiant `votre_pseudo`) :

```python
import os
import sys
from decouple import config

# 1. Ajouter le chemin de votre projet
path = '/home/votre_pseudo/ticket-qr-generator/ticket-qr-scanner'
if path not in sys.path:
    sys.path.append(path)

# 2. (Optionnel) Charger les variables du fichier .env manuellement si python-decouple ne le trouve pas
from dotenv import load_dotenv
load_dotenv(os.path.join(path, '.env'))

# 3. Spécifier le module de configuration (settings)
os.environ['DJANGO_SETTINGS_MODULE'] = 'ticket_qr_scanner.settings'

# 4. Démarrer l'application WSGI
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

4. Cliquez sur **Save** en haut à droite.

---

## 7. Lancer et Tester

1. Retournez dans l'onglet **Web**.
2. Cliquez sur le gros bouton vert **Reload votre_pseudo.pythonanywhere.com**.
3. Visitez l'URL de votre API : `https://votre_pseudo.pythonanywhere.com/api/v1/auth/login/`.

Si vous obtenez une réponse JSON, c'est que l'API est en ligne et fonctionnelle !

### En cas de problème (Erreur 500) :
- Vérifiez les logs d'erreurs depuis l'onglet **Web** dans la section **Log files** (cliquez sur `error.log`).
- Vérifiez que vous avez bien mis `votre_pseudo.pythonanywhere.com` dans la variable `.env` `DJANGO_ALLOWED_HOSTS`.
