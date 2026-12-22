# Koneya

Prototype social web responsive conçu pour le Cameroun. Le monorepo contient Next.js App Router, TypeScript, Tailwind, une API FastAPI indépendante, PostgreSQL, SQLAlchemy 2 et Alembic. Les modules backend sont séparés à la racine de `backend/` : `models/`, `schemas/`, `controllers/`, `routes/`, `services/`, `middleware/` et `db/database.py`.

## Démarrage local

1. Copier `.env.example` vers `.env`, choisir un mot de passe PostgreSQL local et remplacer `SECRET_KEY` par une valeur aléatoire.
2. Installer PostgreSQL localement, puis créer l'utilisateur et la base depuis `psql` :

   ```sql
   CREATE USER koneya WITH PASSWORD 'choisir-un-mot-de-passe-local';
   CREATE DATABASE koneya OWNER koneya;
   ```

   Mettre le même mot de passe dans `DATABASE_URL` dans `.env` (encoder les caractères réservés d'une URL si nécessaire).

3. Dans `backend/`, créer et activer un environnement virtuel, puis lancer :

   ```powershell
   pip install -r requirements.txt
   alembic upgrade head
   uvicorn main:app --reload
   ```

4. Dans `frontend/`, copier `frontend/.env.example` vers `frontend/.env.local`, puis lancer `npm install` et `npm run dev`.
5. Ouvrir `http://localhost:3000`. La documentation FastAPI est disponible sur `http://localhost:8000/docs`.

Aucun Docker Compose n’est utilisé. L’API lit `DATABASE_URL`, `SECRET_KEY`, `ENVIRONMENT`, `FRONTEND_ORIGIN` et les éventuels réglages Matrix dans le `.env` racine. Next.js lit `frontend/.env.local`, notamment `NEXT_PUBLIC_API_URL` et la source de tuiles cartographiques. En développement, l’API ajoute des profils de démonstration uniquement si la base est vide. Compte de démonstration : `aya@koneya.local` / `koneya-demo`.

## Messagerie privée E2EE

La messagerie utilise `matrix-js-sdk` et son moteur de chiffrement Rust/WebAssembly. Les messages des salons Matrix chiffrés sont chiffrés sur l'appareil avant envoi. Le serveur Matrix conserve les événements chiffrés et ne reçoit pas le texte déchiffré. Koneya n'implémente aucun chiffrement maison.

Le module a besoin d'un homeserver Matrix Synapse local ou administré. Sous Windows, Synapse s'exécute dans WSL (Synapse n'est pas officiellement pris en charge nativement sous Windows). Dans WSL Ubuntu, une installation Python locale peut être faite ainsi :

```bash
mkdir -p ~/synapse
python3 -m venv ~/synapse/env
source ~/synapse/env/bin/activate
python -m pip install --upgrade pip setuptools
python -m pip install matrix-synapse
cd ~/synapse
python -m synapse.app.homeserver \
  --server-name localhost \
  --config-path homeserver.yaml \
  --generate-config \
  --report-stats=no
```

Dans `~/synapse/homeserver.yaml`, définir un secret long pour `registration_shared_secret`. Garder l'inscription publique Synapse désactivée : Koneya provisionne les comptes non administrateurs au moyen de l'API d'inscription par secret partagé. Démarrer Synapse depuis WSL :

```bash
source ~/synapse/env/bin/activate
cd ~/synapse
python -m synapse.app.homeserver --config-path homeserver.yaml
```

Dans le fichier `.env` à la racine du monorepo, renseigner les trois paramètres avec le nom de serveur choisi dans Synapse et le même secret :

```dotenv
MATRIX_HOMESERVER_URL=http://localhost:8008
MATRIX_SERVER_NAME=localhost
MATRIX_REGISTRATION_SHARED_SECRET=le-meme-secret-que-dans-homeserver-yaml
```

Le navigateur doit pouvoir joindre l'API Client-Server Matrix à cette adresse. Le serveur généré par Synapse écoute normalement sur localhost:8008. Si Synapse est derrière un proxy local, celui-ci doit transmettre les en-têtes CORS requis pour les clients web. Quand un compte Koneya est créé avec Matrix configuré, un compte Matrix lié est créé. Pour les comptes créés avant la configuration, la page Messages propose l'activation avec le mot de passe Koneya.

Le SDK conserve son état de chiffrement Rust dans IndexedDB du navigateur et la session Matrix est stockée localement. L’utilisateur peut créer une clé de récupération, activer la sauvegarde Matrix, puis restaurer les clés de salons sur un nouvel appareil : la clé saisie est validée contre la sauvegarde du homeserver et reste dans le navigateur. La page permet la vérification SAS des appareils, les demandes entrantes, les accusés de lecture et l’indicateur de saisie. Les images JPEG/PNG/GIF/WebP, audio, vidéo, PDF et fichiers texte jusqu’à 10 Mo sont chiffrés sur l’appareil avant téléversement, puis déchiffrés localement.

Les conversations privées et les groupes Matrix créés par Koneya sont chiffrés. Le module couvre le texte, les pièces jointes et notes vocales chiffrées, les invitations, les accusés de lecture, la vérification interactive des appareils et la sauvegarde/restauration des clés. Les appels et notifications push restent reportés. L’échange de clés multi-appareils doit encore être validé avec plusieurs clients avant un usage public ; aucun homeserver Synapse ne répond sur le port local `8008` et WSL n’a pas de distribution installée, donc le parcours Matrix complet n’a pas pu être essayé contre un serveur réel ici.

## Communautés, groupes et canaux

Les communautés ont des membres, des rôles propriétaire/admin/modérateur/membre et des liens d'invitation à durée et usage limités. Elles proposent des canaux de discussion et d'annonces, publics ou privés. Les canaux privés ont une liste de membres distincte; seuls les responsables peuvent inviter ou retirer un membre. Les publications ont des commentaires et les sondages persistés autorisent un vote par compte, modifiable tant qu'ils restent ouverts. Les rôles et restrictions sont appliqués dans l'API, pas seulement dans l'interface.

## Proximité et événements

La proximité est désactivée par défaut. Le partage peut viser les abonnés ou une sélection, avec durée et précision d’environ 100 m, 500 m ou 1 km, et peut être arrêté à tout moment. L’API renvoie la position arrondie du compte à son propriétaire et des seuls profils suivis et autorisés ; la recherche par rayon reste calculée par l’API Python et n’exige pas PostGIS pour ce volume MVP. La carte Leaflet affiche ces positions approximatives sur des tuiles OpenStreetMap configurables. Le fournisseur cartographique reçoit les tuiles consultées et l’adresse IP ; son service public n’offre pas de garantie de disponibilité. Aucun suivi en arrière-plan ni aucune alerte de proximité ne sont activés.

Les événements peuvent être publics ou privés. L’organisateur peut inviter un nom d’utilisateur, voir les participants et supprimer son événement. Les événements privés ne sont visibles que par l’organisateur et les personnes invitées. Billetterie et paiements ne sont pas inclus.

## Périmètre

Le fil social, les profils, la recherche, les abonnements, les publications avec images locales de développement, likes, commentaires, signalements, stories, événements, localisation contrôlée, communautés, canaux avancés, annonces locales et modération ont des parcours frontend/API. Les annonces n'effectuent aucun paiement. Les identités de bots peuvent être gérées, mais les bots ne s'exécutent pas et n'ont pas de webhooks. L'IA, les paiements Mobile Money, les appels, les notifications push et les applications natives restent reportés. Les cartes de proximité restent sans fournisseur cartographique externe.

## Vérifications

```powershell
cd backend
venv/Scripts/python.exe -m unittest discover -s tests -v
venv/Scripts/alembic.exe upgrade head --sql

cd ../frontend
npm run lint
npm run typecheck
npm run build
```

