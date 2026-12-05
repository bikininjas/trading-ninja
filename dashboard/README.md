# Dashboard v3 — supervision et pilotage

## Dashboard Kraken réel sur refactor

Depuis `dashboard`, lancer `node server.js --kraken`. L’adresse par défaut est
`http://127.0.0.1:8081`. Le serveur lit le hash du mot de passe dans
`dashboard/.env.poc`, variable `DASHBOARD_POC_PASSWORD_HASH`. Le hash peut être
créé avec `backend/scripts/hash_password.py`. Le dashboard s’exécute sur la
boucle locale et la session est authentifiée par mot de passe.

Le compte et les graphiques proviennent de Kraken, le journal d’un PostgreSQL
dédié. Configurer `DATABASE_URL` vers ce PostgreSQL dans
`data/kraken-live.env` et y appliquer les migrations de `backend/db/migrations`.
Le moteur lit la clé Kraken dans `.env.local`. Le mode réel exige les droits
de consultation et de gestion des ordres et refuse les clés autorisant les
retraits. `python -m app.kraken_desk check` depuis `backend` contrôle les
droits et rapproche le compte avec le journal.

Sélectionner jusqu’à 24 paires spot EUR dans **Pilotage**. **Diversifier la sélection**
répartit les candidats entre trois bandes de volume après contrôle du spread
et des minimums Kraken. Le premier candidat change à chaque clôture H4. La sélection
s’applique aux nouvelles entrées. Une position déjà ouverte continue d’être
gérée. **Démarrer la surveillance** lance le moteur réel avec les achats
suspendus. **Autoriser les achats** exige le mot de passe et la confirmation
`KRAKEN REEL`. **Suspendre les achats** coupe les nouvelles entrées tout en
laissant le moteur surveiller les positions. Le pare-feu, la réconciliation,
le journal transactionnel et le stop distant restent dans le moteur Kraken.

Le moteur utilise cassure ou rebond sur H4, volume minimal de 20 000 € par
24 heures, spread au plus à 0,60 %, une position, risque prévu de 3 %,
exposition maximale de 80 % et plafond de 9,37 € par achat. Les minimums Kraken
et le contrôle du carnet peuvent refuser certaines entrées.

Les courbes d’une heure, quatre heures ou un jour utilisent les bougies
clôturées de Kraken. Les repères A et V désignent les achats et ventes
enregistrés. La courbe d’équité se construit avec les relevés du moteur.
[Documentation des bougies Kraken](https://docs.kraken.com/api-reference/market-data/get-ohlc-data)


État au 16 novembre 2026. Le plan de déploiement et de passage au réel est
[ROADMAP.md](../docs/ROADMAP.md).

Le dashboard est une **interface d'administration**, pas un produit grand public. Il
montre ce que fait le bot, laisse mettre en pause ou liquider, et permet de changer les
réglages de risque sans éditer un fichier. Il ne calcule aucun prix, aucune taille et
aucun stop : tout cela reste dans le moteur et dans la Risk Gateway.

## 1. Principes

- **Client mince.** Node.js ≥ 20, `node:http`, `fetch` natif et `node:test`. Aucune
  dépendance npm, aucun framework, aucun build.
- **Le jeton ne va pas au navigateur.** Le JWT de l'API reste dans la mémoire du
  processus Node. Le navigateur ne reçoit qu'un identifiant de session aléatoire dans
  un cookie `HttpOnly`, `SameSite=Strict`.
- **Aucune donnée dans `innerHTML`.** Les thèses du LLM, les symboles et les motifs de
  refus passent par `textContent`. Un texte hostile ne peut pas injecter de balise.
- **Lecture seule par défaut.** Le dashboard observe ; les seules écritures sont les
  commandes explicites, suspension/réautorisation des achats, adoption PAPER,
  expériences et acquittement des incidents, ainsi que le formulaire de réglages.
- **Pas d'argent réel sans les verrous du bot.** Le panic-sell fonctionne aussi en
  `LIVE` (annulation globale puis vente au marché), mais uniquement derrière les trois
  verrous du bot ; le dashboard ne peut pas activer `LIVE` à lui seul.

## 2. Architecture

```text
navigateur
  HTML / CSS / JS, zéro dépendance
  cookie tn_session (HttpOnly) + EventSource /events
        │
        ▼
dashboard/server.js  (Node ≥ 20, 127.0.0.1:8081 par défaut)
  sessions en mémoire, proxy API, SSE, assets statiques
        │  Authorization: Bearer <JWT> (jamais exposé au navigateur)
        ▼
FastAPI /api/*  (127.0.0.1:8080)
        │
        ▼
PostgreSQL (Supabase)
```

Le navigateur ne parle jamais directement à FastAPI. Cette médiation permet de garder
le JWT côté serveur, d'appliquer une CSP stricte et de limiter les routes exposées.

### Flux temps réel

1. `GET /events` ouvre un flux SSE.
2. Le serveur Node interroge `GET /api/status` toutes les `DASHBOARD_POLL_MS`
   (2 000 ms par défaut) et pousse chaque résultat. Un appel en cours empêche
   le lancement d’un autre appel du même flux.
3. Le navigateur met à jour l'état, l'équité, la position, les jauges de risque et le
   compte à rebours d'un éventuel `HALT`.
4. Les statistiques lourdes (`/api/stats`) sont chargées au démarrage puis toutes les
   15 s. L’historique détaillé (`/api/history/...`) est relu toutes les 20 s.
   Les observations sont relues toutes les 30 s, avec un seul appel en vol.

Une session expirée produit un événement SSE `expired` ; la page renvoie vers
`/login`. Si le flux tombe, le bandeau de connexion passe à « hors ligne » mais les
dernières données restent lisibles.

## 3. Les cinq espaces du dashboard v3

La navigation latérale remplace la page unique. Chaque espace possède un lien
permanent (`/#overview`, `/#portfolio`, `/#decisions`, `/#activity`, `/#settings`).
Le navigateur conserve ses formulaires et données entre deux espaces. Sur mobile,
un menu repliable garde la même navigation ; Échap le ferme et le focus est géré
au clavier.

| Espace | Contenu |
|---|---|
| Vue d’ensemble | Situation actuelle, flux API distinct du moteur surveillé, achats autorisés/suspendus, révisions appliquées, causes observées sur 7 jours, compteurs, positions, capital et limites |
| Portefeuille | Disponible, capital actif, réserve, cagnotte, solde engagé, statistiques de transactions et résultats quotidiens |
| Décisions & IA | Dernière analyse du modèle, refus du pare-feu, parcours des cycles, rejeu, diagnostics, politiques, expériences, scores, protections, achats non pris et leçons |
| Activité | Résumés par onglet, recherche locale, anomalies d’ordres, inspection des sources, liens vers les diagnostics, limite 10/25/50 et export CSV des sources filtrées |
| Réglages | Profil, limites modifiables, révisions demandée/appliquée, exemples fictifs en euros, comparaison et glossaire |

Le bouton **Piloter le bot**, accessible dans chaque espace, ouvre les commandes :
pause, reprise, liquidation, suspension des achats, réconciliation et réinitialisation
du coupe-circuit. La liquidation conserve la confirmation `PANIC` et le TOTP frais.
La pause complète est refusée si une position est ouverte ; la suspension des achats
conserve la gestion des positions. Le bandeau d’arrêt reste visible dans chaque espace.

**Actualiser** relit le statut, les statistiques, la santé et l’activité. Il relance également les observations dans tous les espaces. Les réglages en cours de saisie
ne sont pas écrasés : leur bouton **Recharger** est explicite. L’enregistrement
indique une demande en attente tant que le moteur n’a pas confirmé sa révision.

Les graphiques se redimensionnent selon leur largeur réelle. La courbe du capital
se parcourt au pointeur ou avec les touches gauche/droite, Début et Fin. Les états
vides restent explicites et aucune série factice n’est ajoutée au produit. Un statut
incomplet ou un flux coupé conserve les dernières valeurs et leur date de réception.
Un statut de plus de dix secondes est signalé comme ancien. Une réponse HTTP de
statut commencée avant un événement SSE ne peut pas écraser ce dernier. Les appels
de statistiques et de santé ne se chevauchent pas.

L’onglet, la limite, la recherche et la période de courbe sont conservés dans l’URL
(`?table=orders&limit=10&q=BTC#activity` par exemple). La recherche porte sur les
lignes chargées et l’export suit ce filtre. Les compteurs décrivent le lot entier
avant recherche. Les dates des événements incluent année, secondes et fuseau.
Une réponse invalide ou indisponible conserve la dernière lecture du même onglet,
avec sa date et un avertissement. Inspecter une ligne ouvre les valeurs sources
et permet de lancer le diagnostic de la position liée. Un verdict absent reste
inconnu ; un prix moyen sans quantité exécutée n’est pas présenté comme un fill.

L’export CSV est local, limité aux lignes affichées et neutralise les cellules
susceptibles d’être interprétées comme des formules par un tableur. Il n’ajoute
aucune route d’extraction ni aucun accès à la base. Il utilise les valeurs sources
avec leurs décimales et leurs identifiants, sans convertir l’argent en flottant.
Les polices IBM Plex Sans sont servies localement, sous SIL OFL ; aucun CDN
n’est appelé par le navigateur.

La synthèse des motifs porte sur les événements observés des **7 derniers jours**.
Elle distingue opportunités, tentatives et achats exécutés ; elle signale une
collecte tronquée et n’attribue aucun motif certain à la prochaine décision.
Une API joignable ne constitue pas une preuve de vie du moteur : seule une preuve
de surveillance valide et non expirée est affichée comme confirmée.
Voir [l’évaluation et les limites](../docs/audits/2026-11-16/dashboard-review.md).

La connexion reprend le langage visuel du poste de contrôle. Les sessions, la CSP et les
contrats API sont conservés. Le panneau d’observation conserve les contrôles de
révision et les confirmations TOTP décrits dans
[OBSERVATION_ET_RECHERCHE.md](../docs/OBSERVATION_ET_RECHERCHE.md).

### Jauges de risque

Les valeurs de drawdown et de plafond sont des **fractions** côté API (`0.02` = 2 %).
La jauge affiche le rapport valeur / plafond :

- `ok` : moins de 75 % du plafond ;
- `warn` : entre 75 % et 100 % ;
- `danger` : plafond atteint ou dépassé.

Les plafonds hebdomadaire, depuis le plus haut et de pertes consécutives sont
**lecture seule** dans le dashboard. Ils restent modifiables par la configuration
d'exploitation et par les presets ; le dashboard ne les expose pas en écriture pour
éviter qu'un clic désarme un coupe-circuit permanent.

### Activité

L'onglet « Signaux » montre la thèse du LLM, l'action, la conviction et le régime.
« Pare-feu » montre le verdict, le motif de refus, le prix et le risque effectif.
« Ordres » montre le sens, le rôle, le statut, la quantité, le prix moyen et les frais.
« Positions » montre l'ouverture, le statut, l'entrée, la quantité, le net et la raison
de sortie.

Les tables sont limitées à 50 lignes par requête. C'est volontaire : le dashboard est
un poste de supervision, pas un outil d'export. Pour une analyse complète, interroger
la base ou les scripts de rapport.

## 4. Contrat API utilisé

Le dashboard ne relaie que les routes nécessaires. Toute autre route de l'API reste
inaccessible depuis le navigateur.

| Route dashboard | Route API | Réponse utile |
|---|---|---|
| `GET /api/status` | `GET /api/status` | état, équité, position, drawdowns, `recent` |
| `GET /api/stats` | `GET /api/stats` | `pnl`, `equity_curve`, `daily`, `rejections`, `llm`, `shadow`, `lessons` |
| `GET /api/history/{table}` | `GET /api/history/{table}?limit=N` | `{ "table": ..., "rows": [...] }` |
| `GET /api/settings` | `GET /api/settings` | réglages + profils |
| `POST /api/settings` | `POST /api/settings` | révision demandée et état d’application, sans promesse d’application immédiate |
| `POST /api/control/pause` | `POST /api/control/pause` | état |
| `POST /api/control/resume` | `POST /api/control/resume` | état |
| `POST /api/control/panic` | `POST /api/control/panic` | état, TOTP requis |
| `GET /events` | interrogation de `/api/status` | flux SSE |
| `POST /api/control/entries` | même route | suspension ou réautorisation révisionnée, TOTP à la réautorisation |
| `GET/POST /api/insights/*` | routes privées autorisées | parcours, rejeu, expériences et incidents ; détails dans le guide d’observation |

Le kill-switch API suspend les achats et conserve les protections sans appeler
Kraken ; la gestion des positions existantes continue. Le panic-sell et le script
de liquidation sont distincts. Une pause ne remplace pas un HALT humain et une
reprise refuse les intentions non rapprochées. Le quota SQL indisponible apparaît
UNKNOWN, sans valeur fictive d’espace libre.

### Historique

`GET /api/history/{table}` n'accepte que quatre noms :

```text
llm_signals, risk_evaluations, orders, positions
```

Le serveur Node vérifie cette liste **avant** d'appeler FastAPI et renvoie `400` pour
tout autre nom. La limite est ramenée entre 1 et 50 (défaut : 20). Cela évite qu'un
paramètre `limit=100000` transforme le dashboard en extracteur de base.

### Réglages

Modifiables depuis le dashboard :

- profil (`prudent`, `standard`, `aggressive`, `micro`, `swing`) ;
- part maximale par achat (`max_per_trade_pct`) ;
- perte journalière maximale (`max_daily_loss_pct`) ;
- ordres maximum par heure (`max_orders_per_hour`) ;
- conviction minimale (`confidence_floor`) ;
- reprise automatique après un `HALT` (`halt_auto_resume_hours`) ;
- règle d'entrée activée ou non (`entry_rule_enabled`).

Exposés en lecture seule :

- perte hebdomadaire maximale (`max_weekly_loss_pct`) ;
- drawdown maximal depuis le plus haut (`max_drawdown_from_hwm_pct`) ;
- pertes consécutives maximales (`max_consecutive_losses`) ;
- risque par achat du preset (`risk_per_trade_pct`).

Les modifications sont appliquées au **cycle suivant** : le bot relit
`runtime_settings` à chaque boucle. Le dashboard n'écrit jamais dans `.env` ni dans
`.env.local`.

## 5. Sécurité

| Mesure | Détail |
|---|---|
| Jeton | Le JWT reste dans la mémoire du processus Node, jamais dans le navigateur. |
| Cookie | `tn_session`, `HttpOnly`, `SameSite=Strict`, `Path=/`, durée la plus courte entre 7 jours et `expires_in` de l'API. |
| Session | Identifiant aléatoire de 128 bits ; les sessions expirées sont purgées. |
| CSP | `default-src 'self'`, `script-src 'self'`, `style-src 'self'`, `frame-ancestors 'none'`. |
| En-têtes | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`. |
| POST | Vérification de l'origine (`Origin` same-origin) sur les réglages et les commandes. |
| Panic | Code TOTP à 6 chiffres **frais** ; une session volée ne suffit pas. |
| Mode | En `LIVE`, le panic passe par l'exchange (annulation globale + vente) et répond `502` si une vente échoue. Le dashboard ne peut pas passer en `LIVE`. |
| Réseau | Écoute sur `127.0.0.1` par défaut. `0.0.0.0` exige `DASHBOARD_ALLOW_REMOTE=true`. |

**Ne jamais exposer le port 8081 directement sur Internet.** Sans TLS, le mot de passe
et le code Authy circulent en clair. Utiliser Tailscale/WireGuard ou un reverse proxy
HTTPS avec `DASHBOARD_COOKIE_SECURE=true`. Voir D-037.

## 6. Lancer et tester

```bash
# API + dashboard en arrière-plan
scripts/manage.sh start all
scripts/manage.sh status
scripts/manage.sh logs all
scripts/manage.sh stop all
```

Sans le script :

```bash
cd backend && .venv/bin/python -m uvicorn app.api.main:create_app --factory \
    --host 127.0.0.1 --port 8080
cd dashboard && node server.js     # http://127.0.0.1:8081
```

Tests :

```bash
cd dashboard && npm test               # 38 tests Node
cd backend && .venv/bin/python -m pytest  # 981 collectés, dont 65 PostgreSQL opt-in
python scripts/check_dashboard_browser.py /tmp/tn-dashboard-v3
bash scripts/check.sh                   # vérification globale
```

Les tests Node démarrent une fausse API sur un port éphémère : cookie, proxy,
historique borné, refus d'origine, panic TOTP, SSE et expiration de session. Le
`check.sh` vérifie aussi la syntaxe de `server.js`, l'index du code et la cohérence de
la documentation.

### Configuration

Variables d'environnement :

| Variable | Défaut | Rôle |
|---|---|---|
| `API_BASE_URL` | `http://127.0.0.1:8080` | adresse de l'API FastAPI |
| `DASHBOARD_PORT` | `8081` | port d'écoute |
| `DASHBOARD_HOST` | `127.0.0.1` | interface ; ne pas exposer sans TLS |
| `DASHBOARD_POLL_MS` | `2000` | fréquence de rafraîchissement |
| `DASHBOARD_COOKIE_SECURE` | `false` | `true` derrière HTTPS |

Les réglages métier (prudence, part du capital, seuil journalier, conviction,
reprise automatique) ne sont **pas** des variables d'environnement du dashboard :
ils vivent dans `runtime_settings`, côté base, et sont modifiés par le panneau
« Réglages ».

### Exposition réseau

Par défaut, le dashboard écoute sur `127.0.0.1` : il n'est joignable que depuis la
machine. Pour l'ouvrir au réseau, **deux gestes** sont exigés :

```bash
# dashboard/.env
DASHBOARD_HOST=0.0.0.0
DASHBOARD_ALLOW_REMOTE=true
```

Le second geste n'est pas une formalité : sans TLS devant, le mot de passe et le
code Authy circulent **en clair** sur le réseau. Utiliser Tailscale/WireGuard, ou un
reverse proxy HTTPS avec `DASHBOARD_COOKIE_SECURE=true`. Ne jamais exposer ce port
directement sur Internet.

Sous WSL2, `0.0.0.0` rend le port joignable depuis Windows via l'IP de la VM
(`hostname -I`) ; pour le LAN, le pare-feu Windows et un `portproxy` peuvent être
nécessaires. Vérifier avec `ss -ltn` que l'écoute est bien sur `0.0.0.0:8081`.


## 7. Dépannage

| Symptôme | Cause probable | Action |
|---|---|---|
| Redirection vers `/login` en boucle | cookie absent, expiré, ou `DASHBOARD_COOKIE_SECURE=true` sans HTTPS | vérifier l'URL, le cookie, et `DASHBOARD_COOKIE_SECURE`. |
| `hors ligne` dans l'en-tête | flux SSE coupé ou API arrêtée | `scripts/manage.sh status`, `logs all`. |
| Courbe vide | aucune équité enregistrée, ou pas assez de points sur la période | choisir « Tout » ; vérifier `equity_snapshots`. |
| `Historique indisponible` | table non exposée ou API en erreur | utiliser un des quatre onglets prévus ; vérifier les logs API. |
| Réglages refusés (`422`) | valeur hors bornes ou payload incohérent | relire le message, revenir à un preset, réessayer. |
| Page inaccessible depuis le réseau | écoute sur `127.0.0.1` | lire la section « Exposition réseau » de `dashboard/README.md` ; ne pas ouvrir 8081 sans TLS. |
| Session expirée | TTL API plus court que 7 jours | se reconnecter ; la session Node suit `expires_in`. |

## 8. Limites connues

- Le contrôle Playwright/Chromium est automatisé dans la CI, séparément de
  `scripts/check.sh`. Il couvre les cinq espaces, les flux invalides/coupés, le capital, la
  suspension/TOTP, le rejeu, les diagnostics, les profils, le prompt, l’export CSV,
  la connexion et quatre largeurs sans débordement avec une API factice ; ce n’est pas une recette du
  déploiement cible ni de tous les scénarios de flux.
- Les réglages ne demandent pas de TOTP frais : la session 2FA suffit. La question
  reste ouverte dans la feuille de route.
- Les plafonds hebdomadaire, depuis le plus haut et de pertes consécutives sont en
  lecture seule dans le dashboard.
- L'historique est borné à 50 lignes par vue ; les graphiques utilisent au plus 200
  points d'équité.
- Le dashboard ne remplace pas les scripts de mesure : backtests, balayages et rapports
  restent dans `backend/scripts/`.

## 9. Décisions liées

- D-036 — client mince, jeton côté serveur.
- D-037 — exposition réseau et TLS.
- D-044 — réglages d'exécution en base.
- D-045 — session de 7 jours.
- D-062 — historique en liste blanche et plafonds de risque en lecture seule.


### Mémoire d’expérience

Dans **Décisions & IA**, le panneau Mémoire d’expérience montre le dernier passage
du service, ses motifs d’attente, les situations enregistrées, les résultats
exploitables, les simulations ouvertes, les cas écartés et les versions de la
mémoire. La route privée `GET /api/insights/learning` est uniquement en lecture.
Un passage trop ancien ou une actualisation en panne ne reste pas présenté comme
courant. L’interface n’envoie aucune commande d’apprentissage ni de trading.

Les lectures HTTP expirent après dix secondes. Un statut, des statistiques, des
réglages ou une mémoire incomplets conservent les dernières valeurs valides avec
un avertissement ; un statut sans champ `position` n’efface pas une position
ouverte. Un PnL inconnu et les ratios sans perte de référence affichent « — ».
Le profit factor utilise les gains nets divisés par les pertes nettes absolues :
les frais sont déjà inclus dans ces résultats.

Les plans de simulation incohérents sont écartés sans PnL. Une panne de cours
laisse les lignes concernées en attente et n’empêche pas les autres marchés
d’être évalués ; ce passage échoue sans publier de nouvelles leçons.

### Boussole multi-bougies (candidate D-097)

Sur une API compatible, les réglages ajoutent `macro_timeframe`,
`macro_ema_period` et `eval_timeframe`. Le formulaire conserve les révisions et
la prévisualisation ; une cadence modifiée est différée si une position reste
ouverte. La boussole d’une position versionnée reste immuable. Les refus
techniques indiquent désormais EMA, unité et seuil calculé.

Avec une ancienne API, ce bloc reste masqué et aucun champ supplémentaire ne lui
est envoyé. Le moteur/API installé n’est pas remplacé par une modification des
fichiers du dashboard. Détails : [guide](../docs/MULTI_BOUGIES_ET_MARKET_INTEL.md).

### Veille & IA

`/#intel` affiche les titres collectés pour une analyse précise, leurs sources,
dates et liens, la synthèse Qwen 9B et sa réponse finale. Recherche locale,
filtre CoinDesk/Cointelegraph, douze analyses récentes et lien direct par UUID.
Le veto courant reste distinct de l’archive consultée et expire sans attendre
un nouveau chargement. Erreur HTTP : derniers titres conservés, veto non confirmé.
Les anciennes analyses sans sources stockées le signalent explicitement.

Les dix derniers signaux de trading ont leur propre date : thèse conservée,
action retenue, réponse initiale et contexte transmis. La lecture ne déclenche
ni collecte, ni inférence, ni commande financière. Sources/réponse détaillées
exigent 0017 et une API/worker à jour. Le proxy reste authentifié ; les secrets
SQL/Ollama ne sont jamais transmis au navigateur.
