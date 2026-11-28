# JIN STARS v2

Prototype Telegram Bot + Mini App avec profils, JIN COINS, bonus quotidien, mini-défi, catalogue de cartes virtuelles et classement.

## Déploiement Render
Créer un Web Service depuis le dépôt GitHub.
Build Command : `pip install -r requirements.txt`
Start Command : `uvicorn bot:app --host 0.0.0.0 --port $PORT`

Variables :
- `BOT_TOKEN` : token secret du bot.
- `PUBLIC_URL` : facultative ; Render fournit automatiquement `RENDER_EXTERNAL_URL` au service Web.

Après déploiement, envoyer `/start` au bot et ouvrir la Mini App avec le bouton.

## Limites
Prototype de jeu. Les cartes sont des objets de collection fictifs, pas des NFT blockchain.
Aucun achat, paiement Stars, retrait ou échange n'est activé.
Les JIN COINS sont des points sans valeur monétaire, non convertibles en argent ou Telegram Stars.
Render gratuit peut mettre le service en veille et ne garantit pas le fonctionnement 24h/24.
