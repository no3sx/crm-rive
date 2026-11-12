# Mettre CRM Rive en ligne

Ce guide installe l'outil sur un serveur loué, accessible depuis ton téléphone partout, en HTTPS, avec une sauvegarde chaque nuit. Compte une heure la première fois.

Les données du serveur sont distinctes de celles de ton ordinateur : ce que tu as saisi en local avec `make dev` n'est pas envoyé en ligne.

## Ce qu'il te faut

- **Un serveur (VPS) sous Ubuntu 24.04**, par exemple un VPS OVH d'entrée de gamme : 2 Go de mémoire et 20 Go de disque suffisent. Note son adresse IP et l'utilisateur fourni (souvent `ubuntu`).
- **Une adresse pour l'outil**, par exemple `app.example.com`. Ton site reste sur Vercel ; seule cette sous-adresse pointe vers le serveur.

Dans la suite, remplace `ubuntu@1.2.3.4` par ton utilisateur et l'adresse IP de ton serveur.

## 1. Faire pointer l'adresse vers le serveur

Là où tu gères le nom de domaine `example.com` (Vercel ou ton bureau d'enregistrement), ajoute un enregistrement DNS :

| Type | Nom | Valeur |
| --- | --- | --- |
| A | `app` | l'adresse IP du serveur |

Vérifie depuis ton ordinateur (cela peut prendre quelques minutes) :

```bash
dig +short app.example.com
```

La commande doit afficher l'adresse IP du serveur. Sans cela, le certificat HTTPS ne pourra pas être obtenu à l'étape 4.

## 2. Préparer le serveur

Connecte-toi, installe Docker et n'ouvre que les ports utiles :

```bash
ssh ubuntu@1.2.3.4

curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
sudo apt-get install -y make rsync

sudo ufw allow OpenSSH
sudo ufw allow 80
sudo ufw allow 443
sudo ufw enable

exit
```

Reconnecte-toi ensuite : le droit d'utiliser Docker ne s'applique qu'à la connexion suivante.

## 3. Envoyer le code

Depuis ton ordinateur, dans le dossier du projet :

```bash
make deploy h=ubuntu@1.2.3.4
```

La première fois, la commande échoue à la fin avec « Renseigne … dans .env » : c'est normal, le code est envoyé mais les réglages du serveur n'existent pas encore.

## 4. Régler et démarrer

Sur le serveur :

```bash
ssh ubuntu@1.2.3.4
cd crm-rive
cp .env.production.example .env
openssl rand -hex 24    # à coller dans POSTGRES_PASSWORD
openssl rand -hex 32    # à coller dans JWT_SECRET
nano .env
```

Renseigne dans `.env` :

| Ligne | Valeur |
| --- | --- |
| `SITE_ADDRESS` | `app.example.com` (sans `https://`) |
| `POSTGRES_PASSWORD` | la première valeur générée |
| `JWT_SECRET` | la seconde valeur générée |
| `ADMIN_EMAIL` | ton e-mail de connexion |
| `ADMIN_PASSWORD` | un mot de passe d'au moins 12 caractères, sans `$` |

Puis démarre :

```bash
make prod
```

Après une ou deux minutes, ouvre `https://app.example.com` et connecte-toi. Sur le téléphone, « Ajouter à l'écran d'accueil » installe l'icône de l'outil.

Si la page ne s'ouvre pas, regarde ce que disent les journaux avec `make prod-logs`. Un refus de démarrer avec « Configuration de production refusée » indique un secret trop court ou un mot de passe d'exemple dans `.env`.

## 5. Importer ton stock

Envoie ton fichier rempli sur le serveur, vérifie-le, puis importe-le :

```bash
# depuis ton ordinateur
scp import/stock_initial.csv ubuntu@1.2.3.4:crm-rive/stock_initial.csv

# sur le serveur, dans crm-rive
make import-prod f=stock_initial.csv              # vérification, rien n'est écrit
make import-prod f=stock_initial.csv appliquer=1  # import
```

## Sauvegardes

Chaque nuit à 3 h, le serveur enregistre dans `crm-rive/backups/` :

- `base/` : un export complet de la base par jour, gardé 30 jours ;
- `photos/` : une copie de toutes les photos.

Ces sauvegardes sont sur le même serveur que l'outil : si le serveur est perdu, elles le sont aussi. Rapatrie-les régulièrement sur ton ordinateur, par exemple chaque semaine :

```bash
make backup-pull h=ubuntu@1.2.3.4
```

Elles arrivent dans le dossier `sauvegardes/` du projet (jamais commité). Pour forcer une sauvegarde tout de suite, sur le serveur : `make backup`.

### Restaurer une sauvegarde

La restauration remplace toute la base par le contenu de la sauvegarde. Sur le serveur :

```bash
cd crm-rive
ls backups/base/                 # choisir le fichier
docker compose -f docker-compose.prod.yml stop api
docker compose -f docker-compose.prod.yml run --rm --entrypoint /bin/bash backup \
  /restore.sh /backups/base/crm_rive_2026-11-12_0300.sql.gz
docker compose -f docker-compose.prod.yml start api
```

Le script demande de taper le nom de la base (`crm_rive`) pour confirmer.

## Mettre à jour l'outil

Depuis ton ordinateur, après chaque évolution du code :

```bash
make deploy h=ubuntu@1.2.3.4
```

Le code est envoyé, les images sont reconstruites et les migrations de la base sont appliquées au redémarrage. Le fichier `.env` du serveur, les photos et les sauvegardes ne sont jamais écrasés.

## Ce qui protège l'outil en ligne

- HTTPS obligatoire, certificat renouvelé automatiquement.
- Seuls les ports 80 et 443 sont ouverts ; la base de données n'est pas joignable de l'extérieur.
- Après 8 mots de passe faux en 15 minutes, l'adresse d'où viennent les essais est bloquée.
- Les photos ne s'ouvrent qu'avec une adresse signée par l'outil, valable deux jours au plus.
- L'outil refuse de démarrer avec un secret court ou un mot de passe d'exemple.
- Les moteurs de recherche ont pour consigne de ne pas indexer l'adresse.

Pour changer de mot de passe : modifie `ADMIN_PASSWORD` dans le `.env` du serveur, puis `make prod`.
