# Journal de projet — Trading Ninja

Une entrée par session de travail, **la plus récente en haut**. Chaque entrée dit ce
qui a été fait, ce qui l'a vérifié (`commande → résultat réel`), et ce qui a été décidé.
Ce qui est *prévu* va dans `ROADMAP.md`, pas ici.

## 2026-12-05 — Passage du dashboard au marché réel

- Moteur PAPER local arrêté. Le dashboard spot réel lit le compte Kraken, les
  courbes publiques et un journal PostgreSQL local dédié. Les boutons de démarrage,
  d’autorisation des achats et de suspension sont reliés au moteur.
- Les requêtes signées du tableau de bord et du moteur partagent un nonce sérialisé.
  Après correction, premier cycle LIVE terminé en IDLE, entrées suspendues.
- Edge sur le dashboard en service : compte de 9,37 EUR, zéro ordre ouvert,
  137 paires éligibles au relevé et 24 sélectionnées. Courbes dont SOL/EUR,
  mise à jour de la sélection, état du moteur et vue mobile vérifiés.
- 38 tests Node et 76 tests Python ciblés réussis. Rejeu golden historique
  identique.

## 2026-12-05 — Revue du moteur et dashboard PAPER local

- La revue a reproduit la perte de couverture de la première H1 lors d'une
  interruption et la clôture définitive d'un scan après une erreur partielle.
  Le rejeu 90 jours évalue un panier complet par H4, tandis que le moteur
  prospectif applique une rotation du lot. Les verdicts concernent la
  qualification du PoC.
- Lancement du dashboard PAPER sur `127.0.0.1:8081` avec mot de passe seul.
  La vue lit SQLite via le rapport du moteur. Connexion, déconnexion et affichage
  réel de 9,37 EUR vérifiés dans Edge, vue mobile comprise. Test HTTP de la route
  panic refusée sur cette instance.
- 37 tests Node et 10 tests ciblés du PoC et du golden réussis.

## 2026-12-05 — Refonte du moteur pour le proof of concept Kraken

- Branche refactor créée depuis master (6f5bab0). Le moteur historique cumule
  une liste fixe de marchés, un filtre de setup, un vote Ollama et le pare-feu.
  Rejeu golden de départ identique, deux trades perdants sur sa fenêtre figée.

- `python -m app.poc account` a lu 9,37 EUR disponibles via BalanceEx et
  `.env.local`. Premier cycle du profil final : 532 marchés spot EUR recensés,
  147 éligibles, 24 étudiés. Cassure sur ACT/EUR, entrée refusée par le contrôle
  d'écart au signal ou de spread en direct. Aucun ordre réel.
- `python -m app.poc backtest --days 90` : 16 paires historiques avec frais
  taker de 0,80 % par côté, quatre trades sur DOT, FET et ALGO, un gagnant,
  9,18 EUR finaux (−2,06 % net) et 7,32 % de drawdown max.
- Moteur PAPER local lancé en boucle, intervalle de 300 secondes. Reprise du
  journal SQLite et état du processus vérifiés. Les semaines de suivi restent à
  mesurer.
- Python 3.13.17 et PostgreSQL 17 jetable : 1 089 tests réussis, dont sept
  régressions du PoC. Les 34 tests Node passent et le golden reste identique.

## 2026-11-17 — Reprise PAPER après migration 0018

- Seb a exécuté l'installation de reprise : `/opt/trading-ninja/current` pointe
  vers `paper-news9b-schema0018-6e5484ed5911`, moteur systemd PID 2993390.
  La release est D-099 avec uniquement la migration 0018 ajoutée ; les candidats
  locaux de latence et de nettoyage SQL ne sont pas installés.
- Premier cycle après préchauffage : journal moteur 43,391 s, capture SQL
  COMPLETE de 20:52:20 à 20:53:09 UTC (49,0 s), aucune erreur, aucun signal,
  aucune position ouverte, état IDLE et heartbeat confirmé. Le cycle complet
  dépasse toujours le budget de 30 s ; la qualification de latence reste ouverte.
- `bash scripts/check.sh` vert : 999 tests Python hors base, 34 Node et 18
  migrations ; rejeu golden identique. Aucun ajustement de risque effectué.

## 2026-11-17 — Investigation de la latence et de l'arrêt du moteur

- Investigation commencée après transmission de huit durées supérieures à 30 s.
  Le service moteur PAPER est en échec depuis 20:50 CET ; la veille et l'API
  tournent. La fin du journal indique une erreur de connexion asyncpg lors du
  nettoyage ; la cause initiale reste à établir.
- Seb souhaite aussi examiner une hausse du risque PAPER pour les budgets inférieurs
  à 10 EUR. La lecture SQL indique le profil appliqué `micro_budget`, révision 7 :
  risque par position de 3 % et exposition maximale de 50 %. Aucun changement
  de configuration effectué pendant l'investigation.
- Lecture SQL : aucune position ouverte, aucun ordre en attente, aucune sortie
  en attente ni requête d'exécution non résolue ; état PAPER `IDLE`, dernier
  heartbeat à 19:49:38 UTC. L'arrêt ne signifie pas qu'un cycle est en cours.
- Dernier cycle complet : 51,3 s, 25 lectures OHLCV et 12 carnets, sans appel
  au LLM ; environ 3,8 s entre deux paires. Candidate locale : ne lire le carnet
  que lorsqu'une paire atteint le modèle ; le carnet reste calculé avant le prompt.
  Sonde publique sur 12 paires : 28,765 s pour les seules bougies, sans base,
  modèle ou cycle complet ; ne prouve pas le respect du budget de 30 s. Données :
  `audits/2026-11-17/latency-public-probe.json`.
- Vérification finale : 1 082 tests Python réussis sur PostgreSQL 17 jetable et
  Python 3.13.17 ; `scripts/check.sh` vert (999 Python hors base, 34 Node),
  rejeu golden identique. Candidate locale non installée sur le moteur.
- Une erreur de fermeture SQL masquait l'exception initiale : candidate locale
  limite l'attente et conserve l'exception principale. La cause de l'arrêt reste
  inconnue ; aucun redémarrage ni changement du service installé ici.
- Le prévol du moteur exige exactement les migrations de sa release. La release
  système n'a que 0017 alors que la cible a 0018 : une reprise ne passera pas sans
  nouvelle release. L'accès root générique exige un mot de passe ; préparer un
  installateur contrôlé sans modifier la release figée ni sauter le prévol.
- `bash deploy/restore-engine-0018.sh --check` : release D-099 et dix-huit
  empreintes conformes, aucun service modifié. Le mode d'installation prépare une
  copie D-099 avec la seule migration 0018, vérifie le rôle moteur et l'absence
  d'intention ambiguë puis démarre PAPER ; il ne contient pas la candidate locale
  d'optimisation. Le mode root et le premier cycle ne sont pas exercés ici.
- Diagnostic public BTC/ETH/SOL au 17 novembre 20:06 UTC, frais hypothétiques
  0,8 % et glissement 5 pb par côté : à 9,37 EUR, les minima tiennent à 3 %
  et 50 % d'exposition ; à 5 EUR, l'exposition de 50 % bloque les trois paires
  même avec un risque de 10 %. Avec exposition 100 %, 5 % finance BTC/ETH et
  7,5 % finance aussi SOL sur cette mesure. Ce diagnostic n'est pas un verdict
  complet du pare-feu ; 7,5/10 % sont refusés par la limite de 5 % du code.
  Aucune modification de risque ou de budget ; détail et hypothèses :
  `audits/2026-11-17/small-risk-observation.json`.

## 2026-11-17 — Quota Supabase et rétention

- Travail commencé à la demande de Seb : contenir la base sous 450 Mo et organiser
  une purge régulière, en préservant les écritures financières et les protections.
- État initial de trninja : 85 628 595 octets, 324 250 bougies ; aucun digest
  expiré. `0018_storage_budget.sql` appliquée, 18 empreintes vérifiées. Extension
  `pg_cron` 1.6.4 activée ; job privé toutes les 15 minutes. Son premier passage
  réel, temporairement avancé pour la recette, a réussi à 08:37 UTC : statut OK,
  aucun digest ni bougie supprimé. Planification 15 minutes rétablie.
- Dès 390 Mo, purge limitée à 10 000 bougies Kraken de plus de trois ans par jour ;
  digest expiré depuis plus de 30 jours en lots de 1 000. CSV, traces de cycles,
  signaux, ordres, positions et données financières préservés. Sous 405 Mo sur
  PostgreSQL jetable, seule la vieille bougie Kraken a été supprimée, CSV et
  bougie récente conservés ; seconde purge immédiate refusée par la temporisation.
- Droits ciblés vérifiés sur la cible : anon/authenticated, moteur et veille sans
  accès ; API en lecture seule. API mise à jour pour afficher le seuil et signaler
  une maintenance absente depuis 45 min. La base peut néanmoins franchir 450 Mo
  sous écritures externes ou si le job échoue ; DELETE/VACUUM normal ne rendent
  pas immédiatement l'espace au système. Aucun VACUUM FULL automatique.
- PostgreSQL 17 jetable et Python 3.13.17 : 1078 tests réussis ; 34 Node et
  recette Chromium factice réussis, golden identique. Guide : `QUOTA_SUPABASE.md`.
- API redémarrée sans toucher au moteur ni à la veille ; `/api/system/health`
  renvoie la maintenance OK et la cible de 450 Mo. Chromium avec session de test
  injectée confirme l'indicateur réel. Preuve des droits, empreinte et job :
  `audits/2026-11-17/storage-budget-verification.json`.

## 2026-11-17 — Qualification WSL du dashboard

- Qualification commencée à la demande de Seb : contrôler la version installée,
  l'API et les vues avec les données réelles, en conservant le moteur PAPER.
- Sur la cible, le dernier cycle observait douze paires alors que la configuration
  de l'API n'en listait que six. Le diagnostic utilise désormais l'univers du dernier
  cycle capturé et indique sa date. Il suspend la comparaison si le solde date de
  plus d'une heure : le dernier relevé réel date du 12 novembre.
- API candidate en Python 3.13.17, SQL réel et Kraken public : douze paires lues,
  ETH/EUR accepté et solde ancien signalé sans verdict de suffisance ; aucun ordre.
- `bash scripts/check.sh` : vert, 990 Python hors base, 34 Node et 17 migrations ;
  six tests ciblés en Python 3.13.17, navigateur factice et rejeu golden réussis.
- API et dashboard du dépôt redémarrés ; les lancements `manage.sh` ont répondu
  puis disparu à la fin de leur commande. `manage.sh` utilise maintenant `setsid`
  pour détacher les processus ; redémarrages réels puis contrôle séparé réussis :
  PID API 700882 et dashboard 701897. HTTP login 200, route
  privée sans session 401, asset courant reçu. API effective : douze paires,
  ETH/EUR et ancienneté du solde vérifiés sur SQL/Kraken réels. Chromium via
  instance de dashboard temporaire et session injectée : cycles, parcours, douze
  paires et diagnostic confirmés ; le login réel n'a pas été exercé.
- PID moteur 21883 et veille 399 inchangés. `/opt/trading-ninja/current` reste
  sur la release précédente ; API/dashboard actifs depuis le dépôt, sans preuve
  de supervision durable. L'écoute dashboard préexistante est `0.0.0.0:8081` ;
  TLS et exposition réseau n'ont pas été qualifiés pendant cette recette.

## 2026-11-17 — Dashboard : latence, parcours et faisabilité

- Reprise à la demande de Seb : compléter le diagnostic courant, en lecture seule,
  avec les minima publics et une estimation explicitement bornée aux données disponibles.
- Un diagnostic lancé sur une paire autorisée lit Kraken sans clé, calcule le
  minimum au pas, les frais et le coût estimés selon les réglages appliqués connus,
  et compare le dernier solde horodaté. Aucune conclusion globale de risque :
  le pare-feu garde la décision. Données ou taux absents restent inconnus ; les
  frais minimaux et arrondis de frais ne sont pas modélisés.
- Recette Chromium sur API factice : calcul, frais, solde insuffisant et quatre
  largeurs vérifiés. Cinq tests Python ciblés réussis ; rejeu golden identique.
  Contrôle global : 989 Python hors base et 34 Node, 17 migrations vérifiées ;
  77 contrats SQL opt-in non exécutés. L'installation sur la cible reste ouverte.
- Sonde Kraken publique sans clé : BTC/EUR lu à 08:11:51 UTC, minimum calculé
  3,520938 EUR ; frais 0,0281815877520 EUR avec taux et solde fictifs fournis au
  test. Cette sonde ne vérifie ni l'API installée ni la faisabilité réelle du compte.
- Travail commencé à la demande de Seb sur les trois vues. Contrôle initial
  `bash scripts/check.sh` : vert, 984 tests Python et 34 tests Node.
- Le dashboard affiche les durées disponibles et les dépassements de 30 s ; le
  parcours regroupe les événements par paire. Les 50 dernières évaluations du
  pare-feu alimentent une vue historique, avec date, verdict, quantité et motif
  quand ils sont enregistrés. Les minima et frais courants n'y sont pas disponibles.
- `bash scripts/check.sh` : vert, 984 Python et 34 Node ; Chromium avec API
  factice : six espaces et quatre largeurs, durée manquante, dépassement, parcours
  et verdict inconnu vérifiés. Les 503 affichées sont injectées par la recette.
  Aucune installation ni redémarrage ; faisabilité courante encore à réaliser.

## 2026-11-17 — Documentation Kraken et petit budget

- Étude commencée à la demande de Seb : confronter la documentation officielle
  Kraken aux frais, minima et mécanismes d'exécution du bot PAPER.
- Kraken publie 0,40 % maker et 0,80 % taker au premier palier ; le repli de
  configuration était déjà correct, mais `--maker-fees` sans valeur utilisait
  25 pb. Défaut de cette sensibilité porté à 40 pb ; 25 reste accessible en
  valeur explicite, sans changer les mesures historiques. Aucun effet sur les
  ordres PAPER existants ni sur les limites de risque.
- `KRAKEN.md` documente les minima base/cotation, le post-only et les frais
  minimaux/précisions. Une simple baisse du taux simulé ne modélise pas un ordre
  maker : non-fills, remplissages partiels, annulations et protections restent à
  qualifier. Aucune rentabilité supplémentaire démontrée.
- `backtest.py --help` confirme le défaut de 40 pb ; `backtest.py replay` reste
  identique au golden. Contrôle global final et résultats dans cette session.

## 2026-11-17 — Requalification des frais et revue des fichiers historiques

- Reprise à la demande de Seb : rechercher les données, réglages et réponses LLM
  des mesures historiques ; rejouer ce qui est reproductible et distinguer les
  fichiers historiques encore nécessaires de ceux dont le retrait est établi.
- `git show` des sources `1d7eb26` : les balayages swing/mean reversion du
  5 novembre transmettaient bien leurs frais au broker et aux deux fills ; le
  dimensionnement `cost_aware` n'existait pas encore. Pour l'ancien test LLM,
  le tarif du compte/repli et les 144 réponses ne sont pas conservés dans le
  dépôt ou à l'ancien chemin temporaire : impossible d'établir a posteriori 80 pb.
- Lecture SQL repeatable-read, READ ONLY : trois séries H4 figées et empreintes,
  fenêtre 2021-11-05 à 2026-11-05, contraintes du manifeste du 10 novembre.
  Rejeu exploratoire de 36 scénarios à 25/80 pb avec et sans risque net : frais
  vérifiés sur 266 trades. Deux à trois trous H4 par série ; ce n'est pas une
  reproduction certifiée des résultats historiques. Rapport et JSON dans
  `audits/2026-11-17/` ; aucun échange, inférence ni écriture SQL.
- Binance reste une sonde autonome documentée et testée ; les scripts de
  livraison sont épinglés à des empreintes historiques désormais divergentes.
  Aucun fichier historique n'a été retiré ni manifeste actualisé à l'aveugle.
- Chromium via Playwright 1.62 : contrôle navigateur réussi sur six espaces et
  quatre largeurs ; les réponses 503 du test sont injectées volontairement.
  Contrôle initial `bash scripts/check.sh` vert ; rejeu golden et 1061 tests avec
  PostgreSQL 17 jetable avaient été vérifiés lors de la passe précédente.

## 2026-11-17 — Nouvelle passe de dette technique et d'obsolescence

- Revue commencée à la demande de Seb : rechercher les fonctions et fichiers
  inutilisés ainsi que les anomalies techniques, sans supposer qu'un composant
  historique ou appelé dynamiquement est obsolète.
- Suppression de trois fonctions absentes des références du dépôt et non exportées,
  et de variables/imports inutilisés. L'aperçu du kill-switch énumère toutes les
  positions ouvertes, comme la liquidation réelle, au lieu de n'en montrer qu'une.
- L'évaluation LLM swing applique maintenant le taux `--fee-bps` annoncé. Les
  laboratoires swing et mean reversion transmettent le taux effectif du broker au
  calcul du risque sensible aux coûts. Les mesures historiques sont conservées ;
  leurs hypothèses de frais doivent être requalifiées avant utilisation économique.
- La démonstration indique désormais un risque théorique hors frais et un drawdown
  journalier, sans prétendre à une fenêtre de 24 h. Aucun fichier n'a été supprimé :
  les outils historiques repérés restent documentés ou servent les preuves.
- `ruff check --select F` : aucun diagnostic. Python **3.13.17**, PostgreSQL 17
  jetable et 17 migrations : **1061 tests réussis**, dont 77 contrats SQL, avec
  un avertissement de dépréciation Starlette/httpx. Premier essai : 1055 succès
  et six erreurs car ces contrats exigent le port 55432 ; second démarrage arrêté
  pendant l'initialisation ; relance sur 55432 après disponibilité TCP réussie.
- `bash scripts/check.sh` : vert, 984 tests Python hors base et 34 Node. Rejeu
  golden identique, PnL net −34,8828 EUR. Le contrôle navigateur n'a pas pu être
  lancé : Playwright absent des environnements Python disponibles. Aucun service
  ni déploiement n'a été modifié.

## 2026-11-17 — Redémarrage complet sans mot de passe sudo

- Travail commencé à la demande de Seb : étudier une commande couvrant les
  composants installés et des droits système limités à leur gestion.
- Contrôle initial `bash scripts/check.sh` : vert, 979 tests Python hors base et
  34 tests Node ; 17 migrations détectées et jeu SQL de drawdowns annulé.
- `manage.sh` inclut désormais la veille installée dans `all`, son statut et ses
  journaux. Avant une commande système, il contrôle les droits nécessaires ; un
  essai réel de `restart all` sans autorisation a refusé avant arrêt, avec les
  quatre PID inchangés. Redémarrage de la veille simulé : arrêt puis démarrage.
- Règle sudo ciblée validée par `visudo -cf` et installée par Seb : propriétaire
  root, mode 0440, quatre commandes ciblées en NOPASSWD vérifiées. Une autre
  commande systemctl avec sudo sans mot de passe est refusée. `sudo -n systemctl
  start` sur les deux services déjà actifs réussit sans changer leurs PID ; aucun
  service n'a été redémarré ici. Le redémarrage complet reste à exercer.
- Contrôle final `bash scripts/check.sh` : vert, 979 tests Python hors base et
  34 Node ; index régénéré après ajout du script, 17 migrations détectées.

## 2026-11-17 — Rotation des journaux

- Travail commencé à la demande de Seb : rotation quotidienne en `.tgz` et
  suppression après trois jours. Les fichiers API/dashboard et le journal systemd
  du moteur/de la veille ont des modes d'exploitation distincts.
- Rotation des fichiers `scripts/.run/{api,dashboard,engine}.log` avec logrotate,
  répertoire d'archives privé et expiration après 72 h ; cron utilisateur installé
  pour 00:05 et le démarrage WSL. État initialisé, aucun redémarrage. Trois tests
  sur répertoires jetables : archive lisible, conservation de l'écriture ouverte,
  expiration ciblée, reprise après panne de compression et installation cron
  idempotente. `copytruncate` peut perdre des lignes pendant la copie/troncature.
- Les services moteur et MarketIntel écrivent dans journald partagé : leur rétention
  n'est pas modifiée et leurs journaux ne sont pas archivés par cette rotation.

## 2026-11-17 — Revue approfondie de dette technique

- Revue et corrections supplémentaires commencées à la demande de Seb ; préserver
  les changements locaux et les garde-fous existants.
- Le ledger des expériences ne gère qu'une position : refus explicite des réglages
  multipositions et de l'écrasement d'une position ; rollback complet des attributs
  créés pendant une transaction. Les carnets historiques sont choisis par date
  plutôt que par ordre d'entrée, sans lecture future.
- Divergence constatée : PostgreSQL calcule depuis minuit de la session, le
  backtest sur 24 h glissantes, les expériences depuis minuit simulé. Le message
  du pare-feu ne prétend plus que la donnée fournie couvre 24 h ; aucun seuil ni
  calcul du moteur n'est modifié. Arbitrage et qualification inscrits en roadmap.
- Python **3.13.17**, PostgreSQL 17 jetable avec 17 migrations : **1056 passed**,
  dont 77 contrats SQL ; un avertissement Starlette/httpx. `bash scripts/check.sh`
  sur la même base jetable : vert, **979 Python hors base**, 34 Node, 17
  migrations et index conformes. Golden identique sans bless. Aucun déploiement
  ni redémarrage des composants de trading.

## 2026-11-17 — Ménage du code et dette technique

- Revue ciblée à la demande de Seb : recherche syntaxique de fonctions dupliquées
  et lecture des modules concernés, en conservant les modifications préexistantes.
  Les simulateurs partagent désormais les calculs existants d'EMA, de PnL et de
  drawdowns ; le backtest ne parcourt plus trois fois la même courbe par décision.
  Six imports inutilisés ont aussi été retirés ; les exports du paquet sont conservés.
- Contrôle initial interrompu après blocage de tests asynchrones dans le sandbox ;
  relance hors sandbox de `bash scripts/check.sh` : **TOUT EST VERT**, 974 tests
  Python réussis, 77 contrats PostgreSQL opt-in non exécutés, 34 tests Node,
  17 migrations vérifiées et jeu SQL de drawdowns annulé. Index régénéré.
- `cd backend && .venv/bin/python scripts/backtest.py replay` : golden identique,
  PnL net −34,8828 EUR, sans bless. Aucun déploiement ou redémarrage ; la revue
  est ciblée et ne démontre pas l'absence d'autre dette technique.

## 2026-11-16 — Exploitation et accès Windows

- Examen des besoins du dashboard et d'exploitation et de la compatibilité
  Windows. Le runtime existant reste Linux/WSL2 : `fcntl`, permissions Unix,
  systemd, Bash et le lock de dépendances ne qualifient pas un port natif Windows.
- Ajout d'un lanceur PowerShell déléguant aux scripts WSL, avec distribution et
  chemin Linux explicites. Le changement de répertoire est vérifié dans le même
  processus avant exécution : `wsl.exe --cd` seul peut retomber sur le répertoire
  courant si le chemin demandé est absent. Guide `docs/WINDOWS.md` ; README
  corrigé sur migrations et sauvegarde initiale.
- `bash scripts/check.sh` initial puis `check` via PowerShell Windows 5.1 :
  verts, 974 Python exécutés, 77 contrats SQL opt-in non exécutés, 34 Node.
  Depuis PowerShell Windows 5.1, `status` renvoie
  l'état des trois composants ; chemin inexistant refusé avec code 1 et
  composant invalide pour status refusé avec code 2. Les actions de démarrage,
  d'arrêt et de redémarrage n'ont pas été exercées ; aucun service modifié.
- `ss -ltnp` : dashboard actif sur `0.0.0.0:8081` dans WSL, API sur
  `127.0.0.1:8080`. L'accessibilité depuis Windows/LAN et la protection TLS
  doivent être qualifiées ; aucune exposition Internet n'est déduite de cette écoute.
- La CI, l'exploitation et les tests ne prouvent pas un fonctionnement natif
  Windows. La recette sur cible, la mesure économique et la surveillance externe
  restent des travaux distincts ; passage réel toujours NO-GO.

## 2026-11-16 — Revue ciblée Python, veille et tests

- Revue des contrats de risque et de la collecte MarketIntel, et recherche de
  tests Python identiques par comparaison syntaxique. Les changements locaux
  préexistants ont été conservés ; cette revue ciblée n'est pas un audit exhaustif.
- Deux anomalies corrigées dans la collecte : un timestamp Fear & Greed hors
  plage pouvait interrompre toute la collecte, et les dates de publication avec
  fuseaux différents étaient triées comme du texte avant la limite. Les dates
  sont normalisées en UTC ; les 80 titres les plus récents sont retenus et le
  doublon le plus récent est conservé. Le repli reste DEGRADED si une source échoue.
- Un test de collecte est fusionné dans un scénario plus complet, qui conserve
  la vérification Fear & Greed et la déduplication. Aucun autre doublon exact
  de corps de test n'a été identifié par la recherche syntaxique ; les cas
  différents et contrats SQL ont été conservés.
- `bash scripts/check.sh` initial puis final : vert ; final **974 passed**, 77
  contrats PostgreSQL opt-in non exécutés, 34 tests Node et 17 migrations
  vérifiées. `cd backend && .venv/bin/python scripts/backtest.py replay` :
  golden identique, PnL net −34,8828 EUR, sans bless. Index de code régénéré.
- La veille reste un veto basé sur une classification du modèle, désactivé en
  l'absence de digest valide : elle ne prouve ni couverture exhaustive des
  événements ni rentabilité. Latence et contention du 9B restent à qualifier.
  Aucun déploiement ou redémarrage effectué.

## 2026-11-16 — News et réponses Qwen visibles dans le dashboard

- Seb demande les news et ce que dit le LLM. Nouvelle vue **Veille & IA**,
  `http://localhost:8081/#intel` : titres/extraits RSS avec source/date/lien,
  recherche et filtre éditeur, réponse finale du 9B, sentiment/score, actifs,
  Fear & Greed daté et douze analyses récentes. L’archive consultée ne remplace
  pas le veto courant ; expiration locale et lecture interrompue explicites.
- Les dix derniers signaux de trading affichent dates, thèse conservée, action
  retenue, réponse initiale du modèle et contexte transmis. La lecture ne
  lance aucune inférence ni commande financière ; les contrôles peuvent modifier
  l’action retenue. Les replis du code sont distingués des réponses du modèle.
- Migration **0017** pour sources JSON bornées, indice quotidien et réponse finale
  validée (4096 octets). Droits/RLS hérités de 0016 ; aucun article complet
  téléchargé. Titres/extraits limités à 500/1000 caractères ; liens HTTPS des
  deux éditeurs vérifiés, textes RSS/modèle rendus sans HTML. Rétention 30 jours,
  quota D-057 recalculé avec le poids réel des sources plus marge. Les anciens
  digests sans titres conservés le signalent ; aucune reconstruction fictive.
- PostgreSQL 17 jetable local, dix-sept migrations, Python **3.13.17** :
  **1050 passed**, dont **77 contrats SQL**, aucun sauté ; une dépréciation
  Starlette/httpx. Tests sur association source/analyse, droits privés, liens
  malveillants, bornes SQL, quota variable et refus API sans détail privé.
- **34 Node** verts ; Chromium sur **six espaces, 320/390/768/1440 px** :
  filtres, réponse/contexte, sources HTML hostiles, liens sûrs, archive/veto,
  Fear & Greed à zéro, expiration, erreur 503 et payload incomplet. Données
  précédentes conservées sans état sain trompeur ; aucune commande ajoutée.
  Captures `/tmp/tn-intel-news-browser/`, visuellement relues en 390/1440 px.
- `DATABASE_URL=<base locale jetable> bash scripts/check.sh` → **TOUT EST VERT**,
  index généré conforme, migrations et secrets contrôlés. Golden identique,
  net **−34,8828 EUR**, aucun bless. La base jetable est distincte de Supabase.
- 0017 appliquée sur trninja via le connecteur, sous verrou et garde des seize
  empreintes précédentes. `db_migrate.py status` → dix-sept appliquées, aucune
  divergence. RLS active ; `anon`/`authenticated` restent sans lecture.
- Collecte/inférence réelle du candidat avec le LOGIN isolé : **27 titres, 27
  liens, réponse finale valide**, Fear & Greed daté. Aucun modèle téléchargé,
  même `qwen3.5:9b`, aucun réglage financier ou révision SQL modifié.
- `enable-market-intel-news-wsl.sh --check` passé ; authentification sudo requise.
  Après intervention opérateur, installation constatée : release courante
  **paper-news9b-27dc68524124**, **122 fichiers identiques** au manifeste.
  Worker **1751467**, API **1752138**, dashboard **1752929** actifs ; JS servi
  sur 8081 identique à la source, endpoint API et proxy répondent **401 sans
  session**. Le nouveau worker produit un digest **OK**, 27 titres et liens,
  réponse conservée ; la reconnexion au dashboard est nécessaire après relance.
- Moteur **1556355 non redémarré**, code D-098 conservé pendant sa veille,
  heartbeat courant, révision **7** appliquée sans erreur. Le prochain démarrage
  utilisera la nouvelle release compatible avec 0017. La latence de cycle reste
  un chantier séparé ; aucun budget de surveillance relevé.
- D-099 ; preuve `docs/audits/2026-11-16/market-intel-dashboard-verification.json`.


## 2026-11-16 — Déploiement PAPER et MarketIntel sur le même Qwen 9B

- Seb autorise migration 0016, installation du moteur et activation du worker,
  puis précise « garde tout qwen 9b ». Trading et veille utilisent
  `qwen3.5:9b` ; aucun modèle téléchargé ou remplacé.
- `0016_market_intel.sql` appliquée sur trninja via le connecteur Supabase,
  avec verrou et garde des quinze empreintes précédentes. Le coureur du dépôt
  confirme seize migrations appliquées, aucune divergence. RLS active, droits
  publics fermés ; advisor sécurité avant/après : mêmes 17 INFO sur partitions
  privées volontairement sans politique directe, aucun nouveau constat.
- LOGIN privé `tn_market_intel_wsl`, seul membre du groupe NOLOGIN
  `tn_market_intel_writer`, NOSUPERUSER/NOCREATEROLE/NOBYPASSRLS, sans droit
  financier. Secret conservé dans les fichiers privés 0600, jamais imprimé.
- Premier diagnostic 9B : chargement à froid dépassant 5 s, puis JSON tronqué
  car hashes et métadonnées saturaient le contexte 4096. Le worker préchauffe
  désormais le modèle existant (budget 180 s, même mécanisme que le moteur),
  impose `think=false` et transmet tous les titres/descriptions collectés en
  JSON compact. Les métadonnées restent dans l’audit ; parseur strict conservé.
  Les premiers replis DEGRADED restent dans l’historique, suivis de digests OK.
- Après ces adaptations, Python **3.13.17** : **963 passed, 73 skipped**,
  une dépréciation Starlette/httpx. Les 73 contrats SQL de la migration inchangée
  avaient été exécutés dans la qualification précédente. `bash scripts/check.sh`
  sur la cible Supabase 0016 → **TOUT EST VERT**, **33 Node**, index conforme.
  Golden identique, net **−34,8828 EUR**, aucun bless.
- `deploy/enable-market-intel-wsl.sh --check` : sources, dépendances, unité et
  fichier privé conformes. Authentification sudo requise ; Seb exécute ensuite
  la commande préparée et répond « C’est fait ». L’installateur préserve capital,
  risque, univers, nombre de places et `Restart=no`, conserve des copies privées
  des configurations et applique seulement l’activation de veille/modèle 9B.
- Vérification effective : release **paper-market-intel9b-ac2171a16feb**, **119
  fichiers identiques** au manifeste ; moteur **1556355** actif, démarré
  **15:49:21 CET**, API relancée **1557129**, dashboard conservé **951418**.
  Le worker **1556424** est actif et activé au boot ; moteur toujours non activé
  au boot et sans reprise automatique. Premier digest du service **OK**, 25
  articles, daté **14:49:24 UTC**, valide jusqu’à **16:49:24 UTC**.
- Premier cycle moteur **80b685f5-ad93-4826-896e-faef7590fb55**, commencé
  **14:50:04 UTC**, terminé **14:50:49 UTC**, **COMPLETE**, erreurs vides.
  Les douze paires sont sous EMA200 4h + marge : **aucun signal ni achat**,
  état IDLE. Le manifeste confirme PAPER, clés exchange vides, Intel activé et
  même 9B ; révision SQL **7 appliquée 7**, cadence 4h, erreur absente.
  Le heartbeat continue pendant la veille jusqu’à la clôture 16:00 UTC.
  Comparaison des réglages effectifs : profil `micro_budget` et risque de la
  révision 7 identiques au cycle précédent, décimales normalisées ; capital et
  univers conservés. Le manifeste de démarrage précède la première relecture
  SQL et ne doit pas être confondu avec l’accusé de configuration appliquée.
- Export privé du premier paquet puis rejeu sous le Python installé :
  **IDENTICAL**, **181 appels**, mode **OFFLINE_RECORDED_IO**, sans nouvelle
  I/O de trading ni inférence. Preuve `market-intel-first-cycle-replay.json`.
- Limite constatée : durée métier **43 509 ms**, au-delà du budget de surveillance
  de 30 s. Aucun délai de sécurité relevé. La latence du cycle, la contention
  horaire du 9B et la veille longue restent à qualifier ; ce déploiement PAPER
  ne ferme pas R3/R5 et ne démontre aucune rentabilité.
- D-098 ; schéma/droits : `market-intel-target-verification.json` ; état de
  livraison : `market-intel-deployment.json` ; heartbeat et comparaison des
  réglages : `market-intel-runtime-verification.json`, dans
  `docs/audits/2026-11-16/`.


## 2026-11-16 — Multi-bougies et MarketIntel qualifiés localement

- Seb fournit le brief H1/H4/D1, retry/cache OHLCV et veille publique horaire.
- Lecture du moteur : la période EMA est déjà paramétrable au laboratoire, mais
  les séries, le scheduler et le prompt restent partiellement attachés au H4.
  La cadence runtime était refusée à chaud ; les politiques des
  positions existantes doivent rester immuables.
- Le numéro SQL 0010 est déjà appliqué : la veille utilisera une nouvelle
  migration 0016, sans réécrire les quinze migrations précédentes.
- H1-200 et H4-50 couvrent la même durée nominale ; leurs clôtures et coefficients
  d’EMA diffèrent. Aucun résultat économique n’est supposé équivalent.
- Périmètre : code, tests, migration et comparaison locale ; conserver le PAPER,
  ne modifier ni les secrets ni la base hébergée, ni le moteur installé.
- Livré : `MACRO_TIMEFRAME`, `MACRO_EMA_PERIOD` (2–500), `EVAL_TIMEFRAME` et
  alias historique conservé. Séries dédupliquées, pente sur dix jours de la série
  macro, snapshot/logs/prompts explicites, configuration à chaud via fichier ou
  révision administrative. Cadence différée si position ouverte, politiques
  macro immuables, délai du scheduler recalculé pendant l’attente.
  Le surveillant et la couverture théorique utilisent la cadence acquittée
  par le moteur, même si une autre cadence souhaitée reste différée.
- Retry OHLCV à trois appels, attentes 1 s puis 2 s ; CCXT et httpx. Après échec,
  lecture SQL bornée de clôtures causales, continuité et fraîcheur contrôlées,
  avertissement structuré. Réseau en thread, lectures/erreurs reproductibles.
- `app/intel/` : collecte RSS/Fear & Greed concurrente, datée et bornée, hashes,
  schéma Qwen 2.5 14B strict, repli NEUTRAL/DEGRADED, quota D-057 protégé,
  rétention 30 jours, validité deux heures et groupe NOLOGIN sans droit d’ordre.
  Une neutralité de repli ne masque pas une alerte valide. La veille enrichit
  seulement le contexte et oppose un veto ; aucune taille n’en dépend.
  Le digest est relu avant la revalidation finale : une alerte publiée pendant
  l’inférence bloque l’achat. Cette séquence est rejouée sans nouvelle I/O.
- `TN_TEST_DATABASE_URL=<PostgreSQL local 55432/trading_ninja_review>
  uv run --no-project --python /opt/trading-ninja/current/backend/.venv/bin/python
  --with-requirements requirements.lock python -m pytest -o addopts='' -q
  --postgres-test-url <même base locale>` depuis `backend/` → **1036 passed**,
  dont **73 contrats PostgreSQL**, aucun sauté, une dépréciation Starlette/httpx.
  Runtime **Python 3.13.17**, PostgreSQL **17.12** Docker jetable ; seize
  migrations appliquées localement. Cinquante-cinq cas ajoutés depuis la base 981.
  Une première invocation sur 55433 a été refusée par six anciens contrats
  verrouillés sur 55432 ; relance sur 55432, sans relâcher cette protection.
- `DATABASE_URL=<même cible locale> bash scripts/check.sh` → **TOUT EST VERT** :
  **963 Python hors base**, 73 opt-in collectés, **33 Node**, seize migrations,
  index généré et secrets conformes. Le venv de travail de cette commande reste
  en 3.15.2 ; la recette de livraison ci-dessus est bien en 3.13.17.
- `scripts/backtest.py replay` → métriques et empreinte de défaut identiques,
  net **−34,8828 EUR**, aucun `bless` ni réenregistrement. La matrice CLI de
  216 scénarios croisés est également testée ; recettes de cadence H1 et D1
  et absence de lookahead sur données synthétiques.
- Sweep réel rapide : douze scénarios BTC/ETH, trois mois, H4/200/100/50 et
  H1/200/100/50, évaluation H4, pente 1 ATR, frais 80 pb/côté, capital fictif
  indépendant 1000 EUR, profil micro. **Aucun trade** ; pas de classement
  économique ni de modification de défaut. Mesure rejouée après les dernières corrections
  du moteur, JSON identique à la première exécution. Tableau et preuves : `docs/BACKTEST.md`.
  Les bougies ont été lues dans une transaction source READ ONLY, importées
  uniquement sur la base jetable ; aucune ingestion hébergée.
- Chromium/Playwright sous 3.13 : cinq espaces, 320/390/768/1440 px, champs macro
  1h/75 et cadence H1, confirmation/révision et ancienne API sans ces champs
  vérifiés. Captures `/tmp/tn-mtf-dashboard/`. La nouvelle UI reste masquée sur
  l’API installée tant que celle-ci n’expose pas ce contrat.
- Collecte HTTP publique réelle : trois sources répondent, **25 articles**
  récents dédupliqués, Fear & Greed disponible. Le flux CoinDesk canonique est
  sans slash final (sinon HTTP 308). Preuve `market-intel-collection.json`.
  `/api/tags` confirme le tag Qwen 2.5 14B **absent**, modèle de trading présent ;
  aucune charge, installation ni substitution de modèle effectuée. La sortie
  contrainte et les replis du 14B sont testés par transport simulé.
- Manifeste de préparation : **117 fichiers**, `--check` réussi ; exemples
  distincts de worker, configuration privée et unité systemd non activés.
  Supabase reste en **0015**. L’installation exige 0016 et un LOGIN isolé ;
  ne pas remplacer ce groupe par postgres. Les quinze empreintes appliquées
  précédemment n’ont pas été modifiées.
- État de service relu : API **841198**, dashboard **951418**, moteur PAPER
  systemd **842392**, inchangés. Aucun fichier privé ou réglage financier modifié.
  Guide `docs/MULTI_BOUGIES_ET_MARKET_INTEL.md`, D-097 ; preuve synthétique dans
  `docs/audits/2026-11-16/multi-timeframe-verification.json`.

## 2026-11-16 — Dashboard v3 évalué, vérifié et relancé

- Seb demande une évaluation et des améliorations drastiques du dashboard.
- État initial : `bash scripts/check.sh` → **TOUT EST VERT**, 916 tests Python
  hors base, 65 contrats opt-in collectés, 32 tests Node, quinze migrations.
- Revue des cinq espaces et de la recette navigateur existante : diagnostic des
  achats absent de l’accueil, surveillance indépendante enfouie, textes secondaires
  trop petits et signal de connexion confondu visuellement avec l’état du moteur.
- Périmètre : interface et flux de lecture ; aucun changement des règles de risque,
  du capital, des migrations ou des services installés.
- Livré : accueil centré sur la situation, preuve de surveillance expirante,
  révisions et achats autorisés/suspendus distincts, distribution des motifs sur
  sept jours, effectifs séparés et collecte tronquée. Typographie locale IBM Plex
  Sans sous SIL OFL, contraste et lisibilité mobile renforcés, positions avant le
  graphique historique. Une API joignable ne vaut pas preuve de vie du moteur.
- À la demande complémentaire de Seb sur `/#activity` : résumés par onglet,
  recherche locale, inspection des sources, diagnostic depuis une position liée,
  dates complètes, états d’ordre à vérifier et liens conservant les options.
  Export CSV suivant le filtre, identifiants/devise et décimales sources conservés
  sans conversion de l’argent en flottant. Verdict absent rendu inconnu, prix
  moyen sans quantité exécutée masqué, dernier journal conservé sur erreur.
- Lectures du statut sérialisées par flux SSE et dans le navigateur ; observations
  validées puis relues toutes les 30 s, parcours ouverts conservés si la liste des
  cycles n’a pas changé. Une réponse HTTP ancienne ne remplace pas un SSE plus récent.
- `PLAYWRIGHT_CHROMIUM_EXECUTABLE=<Chromium local> uv run --no-project
  --python /opt/trading-ninja/current/backend/.venv/bin/python --with playwright
  --with-requirements backend/requirements.lock python scripts/check_dashboard_browser.py
  /tmp/tn-dashboard-v3` → recette réussie sous Python **3.13.17** : cinq espaces,
  320/390/768/1440 px, pannes, données incomplètes, expirations, minima, recherche,
  décimales/CSV source filtré, diagnostic lié, liens directs et police locale.
  Les deux réponses HTTP 503 de cette recette sont injectées volontairement.
- `DATABASE_URL=<PostgreSQL 17 Docker jetable local, sslmode=disable>
  bash scripts/check.sh` → **TOUT EST VERT**, **916 Python hors base**, **33 Node**,
  quinze migrations et index conformes. Les **65 contrats PostgreSQL opt-in** sont
  collectés mais non exécutés par cette commande. Amorçage local avec `anon` et
  `authenticated` NOLOGIN ; aucune migration appliquée à Supabase par ce lot.
- Syntaxe JS et `git diff --check` réussis. Manifeste de préparation actualisé :
  `bash deploy/enable-multiple-positions-wsl.sh --check` → **110 fichiers** vérifiés,
  nouvelles polices/licence et synthèse incluses. Aucune installation moteur.
- Le dashboard 8081 actif servait les fichiers du dépôt, son processus devait
  recharger la liste des assets. `manage.sh restart dashboard` a arrêté l’ancien
  PID 841795 ; son processus nohup a disparu à la fin de la commande. Relance dans
  une session PTY persistante, **PID 951418**, puis contrôle HTTP séparé : login,
  CSS, JS et deux polices **200**, CSP préservée, statut sans session **401**.
  API **841198** et moteur systemd PAPER **842392** inchangés ; sessions du
  dashboard renouvelées. Écoute préexistante conservée, aucun réglage privé modifié.
  Ce lancement ne constitue pas une qualification de supervision systemd.
- Évaluation détaillée et limites : `docs/audits/2026-11-16/dashboard-review.md`.

## 2026-11-16 — Revue finale validée ; commit et push demandés

- Seb demande une nouvelle passe sur le code et la logique, puis commit et push
  sur `master`. Revue des positions multiples PAPER et de l'installation préparée.
- Le déploiement du service reste distinct ; aucune activation réelle autorisée.
- Corrigé : les achats supplémentaires revalorisent toutes les lignes, puis
  relisent l'équité, le HWM et les drawdowns SQL. Le prix du candidat est lu en
  dernier. Une panne pendant cette revalidation restaure l'état de surveillance
  sans envoyer d'achat ni laisser EXECUTING sans soumission.
- Le plafond cumulé suit aussi l'étranglement après pertes ; la configuration
  multiple annonce effectivement les coûts qu'elle utilise. Un trou d'historique
  ou un curseur absent suspend les achats et laisse traiter les autres protections.
- Le risque estimé affiché dépend du stop courant et des coûts de sortie, sans
  réutiliser un ancien risque initial ni afficher une perte négative après trailing.
- L'installation valide aussi le fichier local de l'API avant l'arrêt du moteur,
  gère espaces/quotes/commentaires et en conserve une copie privée avant bascule.
- Recette finale sous **Python 3.13.17** sur PostgreSQL **17** Docker jetable,
  `trading_ninja_review`, port local **55432** : **981 passed**, dont **65 contrats
  PostgreSQL**, aucun sauté. Treize cas ajoutés depuis la première livraison.
  **32 Node** et recette Chromium/Playwright réussis ; capture de la revue dans
  `/tmp/tn-multiple-positions-final-review/`. Golden identique, net **−34,8828 EUR**,
  aucune bénédiction. Les fichiers privés et les services de production restent
  inchangés ; le test d'installation sans effet et les empreintes sont actualisés.
- `DATABASE_URL=<base locale jetable> bash scripts/check.sh` → **TOUT EST VERT** :
  **916 tests hors base**, **65 opt-in** collectés et exécutés dans la suite de
  livraison ci-dessus, **32 Node**, quinze migrations, index et secrets conformes.

## 2026-11-16 — Positions multiples PAPER vérifiées ; installation en attente

- Seb demande explicitement plusieurs positions ouvertes. Le runtime actuel ne
  surveille que `open_position()` et choisit un achat ; relever uniquement
  `MAX_OPEN_POSITIONS` serait incomplet.
- Périmètre : PAPER, positions distinctes par symbole, stops et sorties séparés,
  snapshots du portefeuille complet, affichage de toutes les positions et risque
  cumulé borné. Aucun relèvement du capital ou activation réelle autorisé.
- Implémenté : surveillance de toutes les lignes, au plus une entrée par cycle,
  revalidation avec cash et risque cumulé, snapshots globaux, cooldown conservant
  la surveillance, sorties protectrices pendant HALT PAPER, liquidation partielle
  explicite en cas de cours manquant et affichage de toutes les positions.
- Plafond de 1 à 5 places, réservé au PAPER au-delà de 1 ; défaut historique 1,
  préparation à 5. Risque et exposition partagés sans relèvement du profil courant.
  D-096 ; aucune migration et aucune modification de golden.
- Python de livraison disponible via `/opt/trading-ninja/current/backend/.venv/bin/python`
  (**3.13.17**). Suite complète sur PostgreSQL **17** Docker jetable,
  `trading_ninja_review` en boucle locale **55432**, avec `TN_TEST_DATABASE_URL`
  et `--postgres-test-url` : **968 passed**, dont **64 contrats SQL**, aucun sauté.
  Vingt cas supplémentaires, dont capital progressif, baisse de la limite de
  places, deux sorties, reprise, panne d'une paire et configuration d'installation.
- `scripts/backtest.py replay` : golden identique, net **−34,8828 EUR**, aucun bless.
  **32 tests Node** réussis. Chromium/Playwright : deux positions et stops distincts,
  liste partielle refusée sans effacement, cinq espaces et quatre largeurs vérifiés ;
  capture locale `/tmp/tn-multiple-positions-browser/multiple-positions.png`.
  Un ancien sélecteur de recette « Derniers cycles » a été remis en accord avec
  le panneau actuel. Index régénéré, syntaxe shell/JS et `git diff --check` vérifiés.
- `DATABASE_URL=<base locale jetable> bash scripts/check.sh` → **TOUT EST VERT** :
  **904 passed**, 64 contrats opt-in sautés par cette commande (tous exécutés dans
  la suite complète ci-dessus), **32 Node**, quinze migrations et index conformes.
- `DATABASE_URL=<base locale jetable> db_migrate.py verify` : 45 relations,
  6 vues, 16 partitions, transactions annulées. Une première invocation utilisait
  par erreur `TN_TEST_DATABASE_URL` pour cette CLI et a donc visé Supabase : sa
  sonde d'écriture a été annulée ; le contrôle a été relancé sur la bonne base.
  Tous les contrats PostgreSQL de la suite sont restés sur la base jetable.
- Installation concrète préparée dans `deploy/enable-multiple-positions-wsl.sh`,
  **106 fichiers** figés dans `multiple-positions.sha256` ; `--check` réussit.
  Elle ajoute SOL/LINK/AAVE/SUI/NEAR après prévol PAPER avec identité SQL limitée,
  prépare une nouvelle release et conserve l'ancienne configuration avant bascule.
- **Non installé ici** : `sudo -n true` refuse sans mot de passe. Le moteur reste
  sur son ancienne release, PID 553685 depuis 10:31 CET ; il n'a pas été arrêté.
  Aucun fichier privé ni réglage financier hébergé modifié par cette préparation.
  Exécution sudo, premier cycle et accusé d'application restent à qualifier.

## 2026-11-16 — Diversification PAPER et diagnostic courant documentés

- Demande : rechercher quatre à cinq cryptos supplémentaires et expliquer
  l'absence de trades PAPER. Lecture du runtime, des règles et des dernières preuves.
- `bash scripts/check.sh` → tout est vert : 885 tests Python hors contrats SQL,
  32 Node, quinze migrations conformes ; Python de travail 3.15.2.
- `manage.sh status`, `systemctl status trading-ninja@engine` et `journalctl` :
  moteur PAPER actif depuis 10:31 CET, cycle complet à 10:32, sept paires sans setup
  car sous EMA200 + marge ; prochaine évaluation à 12:00 UTC (13:00 CET).
  L'état réel est plus récent que les réserves d'installation du 12 novembre.
- Lecture SQL : PAPER IDLE, heartbeat courant, aucune position ni trade,
  entrées autorisées ; révision 7 `micro_budget` appliquée, risque 3 %, exposition
  50 %, dernier solde enregistré 9,37 EUR. Aucune écriture de configuration.
- Recherche web et contrôle public Kraken de treize nouvelles paires : aucun setup,
  toutes sous EMA200 + marge. Candidates préparées : SOL, LINK, AAVE, SUI, NEAR.
  À volatilité courante, LINK et AAVE seulement passent le calcul de financement
  individuel à 9,37 EUR. Cela n'autorise pas un achat et ne prouve aucun rendement.
- KITE montait sur sept jours sur CoinGecko, mais aucun marché KITE dans Kraken
  via CCXT. Les hausses sur 24 h ne sont pas assimilées à une tendance durable.
  Sources et limites : `docs/DIVERSIFICATION_PAPER.md` ; mesures publiques sous
  `docs/audits/2026-11-16/crypto-*.json`.

## 2026-11-16 — Comparatif de réactivité macro H4 vérifié

- Brief : mesurer EMA50/100/200 sur BTC/ETH/SOL, 24 mois, entrées H4/H1,
  pentes 0/1 ATR et coûts 80/25 pb, capital indépendant de 1 000 EUR.
- Défaut 200 conservé ; aucune modification de `.env` ni activation réelle.
- Protocole : stop immédiat = première H4 après l'entrée ; lag apparié dans
  une même reprise sous EMA200, confirmation ultérieure par une entrée EMA200
  gagnante, sans utiliser cette classification rétrospective pour trader.
- Implémenté : EMA50/100/200 et pentes H4, sélection commune règle/pare-feu,
  CLI `--macro-ema-periods`, fenêtre datée et export des sources/trades. Cache
  de snapshots commun aux scénarios, vérifié contre le rejeu sans cache.
- Exécuté : 72 scénarios sur 2024-11-10 12:00 → 2026-11-10 12:00 UTC,
  profil `micro` chargé (1,75 % / 50 %), 60 jours d’échauffement hors mesure.
  À 80 pb, tous déficitaires ; EMA50 N=23–33 contre N=24–37 pour EMA200.
  À 25 pb quelques gains, aucun N≥100. D-095 : conserver EMA200 par défaut.
- Rapport et 72 lignes comparatives dans `docs/BACKTEST.md`, JSON et archive
  des trades sous `docs/backtests/2026-11-16/`. Un trou H4 et trois trous H1
  par paire, sans imputation ; le taux étroit de stops immédiats ne compte pas
  les pertes ultérieures. Appariements de lag très rares et rétrospectifs.
- Vérifié avec le venv disponible Python 3.15.2 : `python -m pytest -o addopts='' -q`
  → **885 passed, 63 skipped** (contrats PostgreSQL opt-in non demandés).
  `scripts/backtest.py replay` → métriques et empreinte identiques, aucun bless.
  `bash scripts/check.sh` → **TOUT EST VERT**, 15 migrations appliquées,
  drawdowns vérifiés avec transaction annulée, index à jour, **32 tests Node**.
  Le runtime de livraison 3.13.17 n’est pas installé dans cet environnement ;
  cette mesure ne constitue pas une qualification de release sur ce runtime.

## 2026-11-12 — Erreur réseau Kraken pendant un cycle (en cours)

- Le moteur systemd s'est arrêté sur `ccxt.NetworkError` après réinitialisation
  de la connexion OHLC BTC/EUR. Kraken répond ensuite HTTP 200. L'état PAPER est
  `EVALUATING`, heartbeat nul, aucune position ouverte, intention financière
  en attente ni sortie en attente observée. Aucune reprise automatique effectuée.
- Correction locale : les erreurs réseau de bougies deviennent des données
  indisponibles, y compris pour une position ; le rejeu conserve leur type.
  Prévol de reprise autorisé en `EVALUATING` seulement sans position ni intentions
  non résolues. Prévol SQL réel réussi avec l'identité limitée. Tests ciblés avec
  Python 3.13.17 et rejeu golden réussis ; installation systemd à effectuer.

## 2026-11-12 — Supervision systemd PAPER du moteur (en cours)

- Seb a installé et démarré `trading-ninja@engine` : prévol de la release réussi,
  systemd actif avec `Restart=no` et `manage.sh status` retrouve le PID 2541681.
  Ollama a confirmé le chargement du modèle ; premier cycle non encore observé
  au moment de ce contrôle. Le service n'est pas activé au boot.
- À la demande de Seb, arrêt de la préparation et des composants :
  `bash scripts/manage.sh stop all` puis `status` confirment moteur, API et
  dashboard arrêtés ; aucune unité Trading Ninja active. Aucun service installé.
- Le LOGIN SQL privé `tn_engine_wsl`, membre de `tn_paper_engine`, et sa
  configuration privée ont été créés ; le prévol PAPER, migrations, état et
  identité du modèle a réussi. Ils restent en place pour une éventuelle reprise.
- Un installateur moteur seul et l'intégration systemd de `manage.sh` sont
  préparés ; l'installation et la recette effective restent à effectuer.
- Seb demande la préparation d'une alternative à tmux. `ps -p 1` confirme systemd ;
  aucune unité Trading Ninja n'est installée. Le contrôle d'installation signale
  Node 24 absent. Le moteur courant reste actif pendant la préparation.
- Le service livré impose une identité SQL PAPER isolée et une reprise manuelle
  après panne ; `sudo -n true` indique qu'une authentification interactive est requise.

## 2026-11-12 — Disponibilité du modèle et reprise du moteur (en cours)

- Le client préchauffe le modèle avant une décision LLM, avec délai borné à
  30 secondes, repli HOLD et espacement des essais si Ollama est indisponible.
  Les tests couvrent chargement à froid, panne et reprise ; préchauffage réel OK.
- Revue des connexions : ledger surveillé et reconnecté hors cycle, heartbeat
  séparé qui annule le travail en cas de perte, verrou financier séparé vérifié
  avant les effets. Le ping ledger et sa reconnexion sont désormais bornés.
  Une panne pendant un cycle n'est pas rejouée aveuglément ; une supervision
  externe reste nécessaire pour redémarrer après perte du heartbeat.
- Le moteur PAPER a été lancé dans une session tmux autonome, sans modifier
  la configuration du système. Après redémarrage avec les corrections, le PID
  2351919 a achevé un cycle en 25,3 secondes et attend la prochaine bougie ;
  aucun setup sur les sept marchés. Cette session ne fournit pas de redémarrage
  automatique après panne ni après redémarrage WSL.
- `scripts/check.sh` après le changement SQL : 863 tests Python réussis,
  63 contrats SQL opt-in sautés, 32 tests Node ; golden identique.

## 2026-11-12 — Veille et reprise du moteur (en cours)

- La durée des tentatives de reconnexion est incluse dans l'attente de la
  prochaine bougie, mesurée avec l'horloge monotone, pour éviter un retard
  supplémentaire après une panne PostgreSQL prolongée.
- Vérifié : 40 tests de reconnexion, ordonnanceur et orchestrateur réussis ;
  rejeu golden identique. `scripts/check.sh` : tout est vert, 861 tests Python
  exécutés et 32 Node. Après lancement depuis une commande maintenue ouverte,
  le moteur PAPER a achevé un cycle (sept marchés, aucun setup) et attendu la
  bougie suivante. Il a disparu sans traceback immédiatement après la fin de
  cette commande ; `status` le confirme arrêté. Ce comportement est observé
  dans cette session, sans preuve du mécanisme exact d'interruption. La veille
  longue et une coupure réseau réelle restent à vérifier.
- `manage.sh` indique maintenant que l'initialisation est en cours au lieu de
  déclarer le moteur prêt après une seconde. Les comptes de tests et l'index
  généré ont été actualisés.

## 2026-11-12 — Ajustement du solde PAPER depuis le dashboard (en cours)

- Ajout d'un formulaire de solde absolu dans Réglages et d'une route API réservée
  au mode PAPER. L'ajustement est confirmé, conserve les snapshots antérieurs,
  met à jour le ledger progressif et refuse une position ouverte.
- Vérification WSL et base jetable restant à faire avant validation.

## 2026-11-12 — `manage.sh` retrouve les processus orphelins

- Si un PID manque, `status` et `stop` recherchent désormais le processus attendu
  par ligne de commande et répertoire de travail exact, puis adoptent son PID.
  Un processus d'un autre répertoire n'est jamais arrêté.
- Vérifié dans WSL : `status` a retrouvé API 252620, dashboard 258904 et moteur
  199312 ; `restart dashboard` a arrêté 258904, relancé 283014, puis `status`
  a confirmé les trois services en cours.

## 2026-11-12 — Reconnexion ledger pendant la veille H4

- Analyse des journaux WSL : cinq démarrages, un cycle chacun, sept paires sous
  EMA200 ; le dernier processus s'est arrêté après `ConnectionResetError` sur la
  connexion PostgreSQL ledger au début du cycle suivant. La décision reste une
  évaluation par bougie H4 clôturée, pas une interrogation d'ordre à haute fréquence.
- Le moteur ping maintenant sa connexion ledger toutes les 30 secondes pendant
  l'attente, la recrée si elle est fermée et signale la veille toutes les cinq
  minutes. Cela ne réessaie aucun cycle financier interrompu.
- Vérifié localement : compilation Python et `tests/test_repository_reconnect.py`
  réussis. Recette WSL avec veille longue et coupure réseau restant à faire.

---

## 2026-11-11 — Revue dashboard v2 et apprentissage : corrections vérifiées

Seb demande une nouvelle passe pour trouver améliorations et bugs. D-094 :
corrections ciblées, sans nouvelle migration ni changement de risque.

- Un statut partiel pouvait effacer une position ouverte ; des statistiques
  incomplètes effaçaient valeurs et courbes ; une mémoire partielle pouvait
  paraître fraîche. Validation avant rendu, dernières données conservées et
  avertissement explicite. Les lectures HTTP expirent après dix secondes et
  libèrent le rafraîchissement. Les réglages incomplets ne remplacent plus le
  formulaire ; un `apply_error` du moteur reste une erreur même à révision égale.
- Le profit factor recomptait les frais au dénominateur de résultats déjà nets.
  Gains nets / pertes nettes absolues ; payoff et profit factor indéfinis sans
  perte, affichés « — ». PnL et breakeven inconnus ne deviennent plus zéro/non.
  Un take-profit absent utilise `null` JSON au lieu de la chaîne `None`.
- Huit reproductions de simulation échouaient avant correction : prix corrompus
  après une sortie valide, correction du seul volume, quatre plans invalides,
  panne d’un marché et contexte invalide bloquant le lot. Les plans sont validés
  et exclus sans PnL inventé ; seules les bougies utiles jusqu’à la sortie comptent.
  Une panne de cours laisse les lignes concernées en attente, traite les autres
  et journalise `FAILED / SIMULATION_DATA_UNAVAILABLE` avec le nombre terminé.
  Pas de relecture ni publication sur ce passage ; la mémoire précédente reste.
  Le contrat SQL confirme l’exclusion sous les seuls droits du learner.

Vérification locale avec Python **3.13.17** et le lock :
`TN_TEST_DATABASE_URL=<base jetable locale> python -m pytest -o addopts='' -q
--postgres-test-url <base jetable locale>` → **921 succès**, dont **63 PostgreSQL**,
aucun test sauté ; seul avertissement Starlette/httpx déjà présent.
`python scripts/backtest.py replay` → golden identique, net **−34,8828 EUR**.
`python scripts/check_dashboard_browser.py /tmp/tn-review-browser-final` → cinq
espaces sur API factice, réponses partielles, timeout, conservation des données, erreur moteur,
expiration mémoire, contrôles TOTP, CSV et quatre largeurs vérifiés. Les dates
de recette suivent désormais l’horloge Chromium après ses avances simulées.
`DATABASE_URL=<base jetable locale> bash scripts/check.sh` → **TOUT EST VERT** :
858 tests hors base, 63 SQL opt-in sautés par cette commande (tous exécutés dans
la suite complète ci-dessus), **32 Node**, quinze migrations locales conformes,
drawdowns transactionnels, index et documentation cohérents. Ce contrôle utilise
le venv de travail 3.15.2 ; la suite de livraison a été exécutée sous 3.13.17.

Ces tests n’activent aucun moteur ni worker et n’écrivent pas sur Supabase. Les
résultats clos restent inchangés. La mesure économique de la mémoire sur des
données nouvelles et l’installation du service WSL restent à faire.

---

## 2026-11-11 — Migration 0015 appliquée sur Supabase après autorisation

Seb a explicitement autorisé les migrations Supabase. Sur **trninja**, la migration
`0015_paper_learning.sql` a été appliquée via MCP, après prise du verrou 873421
et vérification transactionnelle des quatorze empreintes précédentes. Le registre
applicatif contient désormais quinze migrations ; l’empreinte de 0015 est
`bd7eb2ad95b3e4f135e7d13bbb628a6fb8a929ebeec8c1b638c0bb7f05f47ef2`.
Aucun fichier de migration existant n’a changé.

Vérifications hébergées **en lecture seule**, le 11 novembre à 10:18 UTC :
quinze SHA-256 identiques au dépôt, `simulation_context` JSONB non nullable,
`learning_runs` et contraintes présents, RLS activée et politiques PAPER conformes.
Le rôle `tn_paper_learner` est NOLOGIN, sans privilège élevé ; accès aux résultats,
simulations et mémoires prévu, aucun droit d’ordre, position écrivable, état,
réglage ou maintenance. `anon` et `authenticated` n’ont aucun accès au nouveau
journal ; l’API peut seulement le lire. Lectures du groupe exécutées sous
`SET LOCAL ROLE` dans une transaction READ ONLY annulée, sans visibilité hors PAPER.
Aucune donnée financière ni aucun résultat fictif inséré pour cette vérification.

Advisors sécurité : mêmes 17 notices INFO sur les partitions privées sans policy,
aucune nouvelle alerte liée à la migration. Référence :
https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy
Preuve structurée :
[audit](audits/2026-11-11/learning-migration-verification.json).

La migration est installée ; le LOGIN privé, les secrets et le service WSL restent
à préparer. Aucun moteur ni worker lancé et aucun mode financier modifié. Les
preuves locales antérieures (906 tests Python, 32 Node, Chromium et golden)
restent attachées au même fichier SQL et au commit f08d194.

---

## 2026-11-11 — Migration Supabase autorisée : application commencée

Seb autorise explicitement les migrations Supabase après le refus de la revue
automatique. Cible confirmée : trninja, PostgreSQL 17, en 0014. Le fichier 0015
testé sur base jetable conserve son empreinte
`bd7eb2ad95b3e4f135e7d13bbb628a6fb8a929ebeec8c1b638c0bb7f05f47ef2`.
Appliquer avec verrou et garde sur les empreintes des quatorze migrations, puis
vérifier les objets et les droits ; ne pas confondre migration et service activé.

---

## 2026-11-11 — Mémoire PAPER automatique : code et recette locale livrés

D-093 : nouveaux plans prospectifs dans `shadow_trades`, coûts/période/horizon
figés à la décision et journal `learning_runs`. Le worker indépendant évalue les
OHLC publics, exclut les cas ambigus/incomplets et ne clôture qu’au stop, objectif
ou horizon prévu. Les leçons PAPER sont relues au cycle suivant par le moteur.
Leurs sources, version, modèle et empreinte restent traçables. Échantillon de
20 résultats puis 5 nouveaux, cadence maximale quotidienne et expiration à 30 j.

Le worker refuse LIVE avant accès SQL. Le nouveau groupe NOLOGIN n’a aucun droit
d’ordre ou de réglage. Verrous distincts du moteur, protection contre doublons,
CAS de mémoire et publication atomique mémoire/journal ; perte de verrou ou
passage remplacé refusent la publication. CLI et service systemd préparés, aucun
service activé. Le dashboard montre état daté, résultats exploitables, cas exclus,
attentes et historique ; la route privée reste en lecture seule.

Preuves locales, Python **3.13.17** avec `requirements.lock`, PostgreSQL **17**
Docker jetable `trading_ninja_review`, boucle locale 55432 :

- Les quinze migrations s’appliquent ; `db_migrate.py verify` valide le schéma,
  RLS, droits publics et écritures annulées (45 relations, 6 vues, 16 partitions).
- Suite complète : 898 succès et 6 contrats d’enveloppes initialement sautés faute
  de `TN_TEST_DATABASE_URL`, puis ces 6 contrats réussis avec leur opt-in. Deux
  contrats supplémentaires couvrent la perte du verrou et un passage remplacé.
  Validation finale avec les deux opt-ins : **906 succès, aucun test sauté**,
  dont 62 contrats PostgreSQL, en 20,10 s sur Python 3.13.17.
- `DATABASE_URL=<base locale jetable> bash scripts/check.sh` → TOUT EST VERT :
  844 tests hors base + 62 opt-in collectés, quinze migrations locales vérifiées,
  drawdowns annulés, documentation/index/secrets cohérents et 32 Node réussis.
- Golden `scripts/backtest.py replay` identique : net -34,8828 EUR, aucune
  bénédiction ni changement de risque. 32 tests Node réussis.
- Chromium : cinq espaces, mémoire non démarrée/publiée/ancienne, panne conservée,
  historique texte hostile non interprété, TOTP, profils, export et quatre largeurs
  sans débordement. Captures `/tmp/tn-learning-browser/`.

**Migration hébergée bloquée** : la revue automatique a refusé
`supabase.apply_migration` car l’autorisation de coder et pousser ne couvre pas
la modification externe du schéma, d’un rôle et des droits/RLS. Aucun contournement.
La base trninja reste en 0014 ; 0015 attend l’accord explicite de Seb. Les quinze
migrations locales sont conservées sans éditer les quatorze déjà appliquées.
Advisors avant migration : 17 notices INFO sur les partitions privées sans policy,
situation attendue car accès via parents uniquement ; aucune nouvelle table hébergée.
Référence : https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy

---

## 2026-11-11 — Apprentissage PAPER automatique : lot commencé

Seb demande l’implémentation puis commit et push sur master. Réutiliser les tables
`shadow_trades` et `lessons` : automatiser évaluation, mémorisation et statut sans
dupliquer le portefeuille. Le worker doit refuser LIVE, éviter les relectures des
mêmes résultats et conserver une provenance explicite des simulations. Recette
du worker, des requêtes, du dashboard et golden de régression avant publication.

---

## 2026-11-11 — Dashboard v2 : interface refaite et recette vérifiée

D-092 : remplacement du HTML, de la feuille de styles, de la connexion et de
l’identité visuelle. Navigation par liens permanents vers cinq espaces : vue
d’ensemble, portefeuille, décisions/IA, activité et réglages. Résumé limité à
quatre indicateurs, courbe de capital, état du bot, plafonds et position ; les
outils détaillés sont rangés dans leurs espaces. Le pilotage est disponible dans
un dialogue dédié, avec les confirmations existantes. Exemples et glossaire des
profils conservés, explication déplacée à côté du formulaire.

Graphiques redimensionnés selon le conteneur, exploration au clavier de la courbe,
menu mobile avec gestion du focus, textes de santé en français, export local CSV
des seules lignes affichées avec neutralisation des formules. Un statut invalide
ou une coupure ne remplace plus les valeurs et leur date de réception. Une réponse
HTTP commencée avant un statut SSE n’écrase pas celui-ci. Statistiques et santé
sans chevauchement. Le dialogue de prompt se ferme sans interaction préalable
avec le graphique. L’enregistrement des réglages distingue demande et application
confirmée.

Vérifications réelles :

- `npm test --prefix dashboard` → 31 réussis ; cookie, CSP, proxy, TOTP et SSE.
- `python scripts/check_dashboard_browser.py /tmp/tn-dashboard-v2` → succès sous
  Chromium avec API factice : navigation, flux invalide/coupé, capital, expiration
  des protections, suspension/réautorisation TOTP, rejeu, diagnostics, profils,
  prompt, export CSV neutralisé, commandes ouvertes/annulées sans mutation,
  deep links, graphique au clavier et 320/390/768/1440 px sans débordement.
- `bash scripts/check.sh` hors du bac à sable → 824 tests Python réussis,
  54 contrats PostgreSQL opt-in sautés, 31 Node réussis. Le contrôle global reste
  rouge sur la vérification SQL : `DATABASE_URL` et `NEXT_PUBLIC_SUPABASE_URL`
  absents. Aucune recette de base ni de déploiement réel revendiquée.

Le premier contrôle dans le bac à sable bloquait sur les serveurs locaux ; arrêté,
puis relancé hors du bac à sable. La recette a aussi révélé des attentes de
navigation trop immédiates et un contrôle Node attaché aux anciens libellés :
ils suivent maintenant les espaces visibles et les identifiants des commandes.
Captures locales dans `/tmp/tn-dashboard-v2/`. Aucun changement du moteur, du
schéma, de la configuration financière ou des données réelles.

---

## 2026-11-11 — Dashboard v2 : refonte commencée

Seb demande de repartir intégralement de zéro. Refonte de l’interface et de son
organisation en cinq espaces, avec supervision synthétique, pilotage explicite,
réglages accompagnés et adaptation mobile. Conservation du proxy de session,
des contrats API et des confirmations existantes. Vérification initiale lancée
avec `bash scripts/check.sh` ; recette navigateur à effectuer après réalisation.

---

## 2026-11-11 — Profils expliqués dans l'interface, recette débutant vérifiée

D-091 livrée : aide visible dans Réglages, comparatif de tous les profils,
exemple fictif modifiable en euros, distinction argent engagé/perte prévue au
stop et avertissement nano. Les valeurs suivent les curseurs et le profil ;
elles utilisent les limites courantes pour le profil déjà chargé, avec frais
inclus ou exclus explicitement selon sa configuration. L'exemple ne modifie
aucune configuration et reste hors du payload d'enregistrement.

Glossaire : stop non garanti, frais/différence de prix, objectif non prévisionnel,
conviction non assimilable à une probabilité et arrêts de sécurité. Les montants
minimums refusés et les résultats mécaniques perdants restent visibles. Les
nouveaux profils ne sont pas présentés comme une voie automatique vers LIVE.

Vérification réelle : 878 tests Python dont 54 PostgreSQL réussis, golden identique
(-34,8828 EUR), contrôle global et 31 Node verts. Chromium vérifie nano à 5 EUR
(0,25 EUR de perte prévue et avertissement), micro à 9,37 EUR (4,69 EUR engagés,
0,28 EUR de perte prévue), curseur à 25 % (2,34 EUR), saisie française avec
virgule et exemple invalide sans blocage de l'enregistrement. Glossaire et
comparaison ouverts, desktop/mobile sans débordement. Le premier test cherchait
du texte dans un glossaire fermé ; corrigé en ouvrant celui-ci. L'inspection
visuelle mobile a révélé un tableau trop serré : remplacé par des fiches sur
petit écran et suppression des artefacts d'arrondi. Captures locales :
`/tmp/tn-profile-guide/`. Aucun ordre, changement de risque ou écriture Supabase.

---

## 2026-11-11 — Explications des profils pour débutants : lot commencé

Seb indique ne pas connaître le trading, la crypto ou les risques. Ajout d'une
aide visible dans Réglages, comparaison de tous les profils et exemples en euros
sans mutation de budget. Vérifier la sélection, les valeurs modifiées, la
concentration nano et le rendu mobile avant publication.

---

## 2026-11-11 — Trois profils petits budgets livrés et mesurés

D-090 : `petit_budget` (1,5 % / 50 %), `micro_budget` (3 % / 50 %) et
`nano_budget` (5 % / jusqu'à 100 % sous 50 EUR). Choix manuel PAPER, stop 2,5 ATR,
cible 3,5 R, frais/glissement inclus, une position, arrêt après deux pertes.
L'ancien micro est conservé. Les presets, API et dashboard sont cohérents ; la
sélection remet à zéro les anciennes surcharges, et l'exposition nano réduite
est effectivement respectée. Une exposition incompatible retourne un refus API,
pas une exception 500. Guide : `PROFILS_PETITS_BUDGETS.md`.

162 diagnostics sur instantané public du 10 novembre : micro à 9,37 EUR finance
BTC/ETH/SOL en base et sous stress. Nano à 5 EUR finance les trois en base,
mais refuse SOL sous stress au plafond de risque ; à 3 EUR et moins, tous sont
refusés. Les nouveaux exemples de déploiement utilisent micro sans surcharges.
La révision SQL souhaitée reste prudent assoupli : aucune sélection automatique,
écriture Supabase, migration, activation LIVE ou ordre réel dans ce lot.

Rejeu mécanique du runtime sur 2026, paramètres déclarés avant mesure, sans
Ollama ni recherche de variante gagnante : **deux trades perdants puis arrêt**
pour micro et nano. Micro : 9,37 → **8,9211623644 EUR** en base, **8,8670825842**
sous stress. Nano : 5 → **4,5494073298 EUR**, puis **4,5169372027** sous stress.
Les cycles ultérieurs refusent au coupe-circuit ; pas de reprise automatique pour
fabriquer davantage de trades. Aucun bénéfice ni qualification LLM démontré.
Plans, résultats et matrice : `audits/2026-11-11/`.

Validation : **878 tests Python dont 54 PostgreSQL réussis**, golden identique
(-34,8828 EUR), Chromium desktop/mobile avec sélection nano à 100 %, envoi du
réglage, retour micro à 50 % et absence de débordement. Le premier essai SQL a
échoué car PostgreSQL local était arrêté depuis la session précédente ; relancé
sur la base jetable puis suite complète réussie. Un test réutilisait deux fois
un code TOTP et une assertion d'un autre test ; corrigé avant validation.
La recette WSL et les preuves économiques restent ouvertes.

---

## 2026-11-10 — Profils petits budgets : lot commencé

Seb demande des profils pour 9,37 EUR et moins. Préparation de trois profils
PAPER explicites, sans sélection automatique ni modification LIVE. Vérification
du financement et du risque net, y compris refus sous minima, puis rejeu golden.

---

## 2026-11-10 — Groupes SQL PAPER appliqués et vérifiés sur Supabase

D-089 livrée : migration **0014_paper_service_roles.sql** réellement appliquée
sur trninja via le plugin Supabase, après 26 tests ciblés puis **861 tests Python
réussis dont 54 PostgreSQL** locaux. Les quatorze empreintes correspondent au
dépôt. Quatre groupes NOLOGIN/NOBYPASSRLS, ledger filtré PAPER, sonde en lecture
seule, surveillant limité aux observations et HALT sans reprise ni heartbeat.
Moteur/API ne peuvent écrire une observation saine ; le prévol refuse une
connexion administrateur ou des groupes multiples/inadaptés.

Lectures réelles `SET LOCAL ROLE` sur Supabase pour chacun des quatre groupes :
aucun mode autre que PAPER visible, pas de maintenance, lecture des quatorze
migrations, droits d'ordre/heartbeat/observation conformes. Les tables positions,
orders, execution_requests et decision_cycles restent vides ; aucun LOGIN ou mot
de passe créé. Preuve : `audits/2026-11-10/paper-roles-verification.json`.
Taille cible 78 894 771 octets, plancher libre respecté.

Advisors après application : santé sans constat, aucune alerte sécurité de niveau
WARN/ERROR ; 17 INFO RLS sans policy concernent les partitions, accessibles aux
services uniquement par leurs parents. [Référence du contrôle RLS](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy).
Les deux clés étrangères signalées ont désormais un index. Les 63 index encore
inutilisés sont conservés en l'absence d'activité, sans les supprimer pour verdir
l'advisor. [Référence du contrôle des index](https://supabase.com/docs/guides/database/database-linter?lint=0005_unused_index).

Contrôle global vert : 807 tests hors base et 54 ignorés, 31 Node, quatorze
migrations locales, drawdowns et index. Les droits sont exercés avec le vrai
runtime local, incluant création PAPER et paquet complet ; les mutations LIVE,
reprises par le surveillant et faux heartbeat sont refusés. La CI du lot
économique `b92eda4` est verte :
[42849734757](https://github.com/bikininjas/trading-ninja/actions/runs/42849734757).
La création privée des identités de connexion et la recette WSL restent à faire
quand la cible sera accessible ; aucun statut prêt ni ordre réel n'est déduit.

---

## 2026-11-10 — Droits SQL PAPER : lot commencé

Après `b92eda4`, préparation de groupes privés sans connexion, permissions
explicites et RLS PAPER. Seb autorise l'application via le plugin Supabase ;
aucun mot de passe, connexion de service ou armement réel n'est créé par la
migration. Advisors cible relus avant changement : sécurité INFO pour RLS sans
policy, santé sans constat ; deux clés étrangères sans index et index encore
inutilisés, en l'absence d'activité de trading. Recette locale avant application.

---

## 2026-11-10 — Historique complété, prudent assoupli et refus économique mesuré

Supabase trninja contient désormais **324 250 bougies**, après ajout réel de
543 bougies récentes et 333 H1 reconstruites depuis les transactions publiques.
Les 81 H4 de contrôle concordent en OHLC et volume exact. Export public figé de
137 767 lignes, empreinte source stable avant/après ; fichiers et protocole
reproductibles décrits dans `audits/2026-11-10/ECONOMICS.md`. Les 77 bougies encore
manquantes depuis septembre 2022 sont conservées comme limite ; aucun prix
synthétique n'est ajouté. Aucune donnée financière créée ou modifiée.

D-088 : à la demande explicite de Seb, candidat à **0,75 % de risque et 30 %
d'exposition**, contre 0,5 % / 20 %. Surcharges cohérentes dans les trois exemples
de services et réglage souhaité PAPER Supabase en révision 1, sans révision
appliquée. LIVE reste à son payload initial vide ; aucun moteur ni ordre lancé.
Budget total 9,37 EUR inchangé, une position, stops, confiance et drawdowns conservés.

Mesure gelée : deux profils × deux coûts, chacun **1 882 cycles, 358 propositions,
358 refus RISK_LIMIT_EXCEEDED, zéro achat**, aucune erreur. Cash et buy-and-hold
finançable restent à 9,37 EUR. Le plafond assoupli de 2,811 EUR reste sous les
minima observés. Il ne s'agit pas d'une performance sans perte : aucun risque de
marché n'a été pris. Aucun Ollama, aucune validation indépendante du LLM.

Python 3.13.17 : **851 tests réussis dont 44 PostgreSQL** sur base locale jetable ;
golden identique (-34,8828 EUR). Contrôle global vert (807 hors base, 44 ignorés,
31 Node, migrations, drawdowns, secrets et index). La première exécution ciblée
dans le bac à sable a été arrêtée car son travail asynchrone ne finissait pas ;
la suite complète hors bac a réussi. La CI du master précédent `a9b0212` est
verte : [42842083462](https://github.com/bikininjas/trading-ninja/actions/runs/42842083462).
R4 reste non validée, WSL indisponible, dump initial optionnel.

---

## 2026-11-10 — Données et qualification économique : lot commencé

Seb demande de réaliser tout le reste, avec WSL et opérations dépendantes de son
go toujours en attente. Début de l'audit de continuité, du complément public de
l'historique et des mesures économiques reproductibles sans modèle disponible.
`master` synchronisé sur `a9b0212`. Aucune hausse de capital, activation LIVE ou
ordre réel n'est inclus. Seb a ensuite autorisé les opérations Supabase et demandé
un prudent un peu assoupli. Le dump initial reste optionnel.

---

## 2026-11-10 — Progression du cycle et annulation : lot vérifié

Après publication du bundle `aa8255a`, fermeture du point R3 restant : un event loop
vivant peut héberger un cycle asynchrone qui ne progresse plus. La sonde va relire
directement le dernier cycle avec un budget explicite, indépendant de H4/D1. La
capture doit aussi conserver `CancelledError` comme échec, sans faux COMPLETE.
La qualification de ce budget sur le WSL et du canal réel reste à effectuer.

**D-087 livrée.** Budget de cycle trente secondes et budget après échéance H4/D1
de trente secondes, distincts du heartbeat. Le surveillant ouvre un incident/HALT,
la sonde relit directement le dernier cycle et l'API expire son verdict à la plus
proche des trois échéances. La fraîcheur du surveillant est de deux intervalles,
soit trente secondes pour le bundle, timer de sonde toutes les dix secondes.
Une annulation conserve FAILED et EXECUTION_UNCERTAIN après soumission commencée.
Aucune vente, annulation d'ordre ou modification de risque n'est ajoutée.

Mesure réelle sur PostgreSQL 17 local : une coroutine reste bloquée pendant que
son heartbeat et une observation artificiellement saine continuent. La sonde
détecte RUNTIME_STALLED en **30,775 secondes**. Ce test utilise un polling et un
heartbeat d'une seconde, une notification injectée localement et aucun moteur
de trading : il ne prouve pas les délais du WSL, du timer de production ou du
webhook réel. Preuve : `docs/audits/2026-11-10/cycle-qualification.json`.

Python 3.13.17 : **835 tests réussis dont 44 PostgreSQL**, golden identique
(-34,8828 EUR), contrôle global vert (791 hors base, 44 ignorés, 31 Node, migrations,
drawdowns et index). Le nouveau contrat SQL vérifie le cycle directement malgré
un ancien corps d'observation sain ; les annulations avant/après soumission sont
couvertes. Un premier test navigateur a expiré en attendant un état sain dans une
fenêtre d'une seconde ; l'expiration utilise maintenant l'horloge pilotée du
navigateur. Le bouton de rafraîchissement est désactivé pendant une lecture pour
éviter un clic ignoré. Recette Chromium desktop/mobile passée après correction.

La CI du bundle `aa8255a` est verte :
[42839370035](https://github.com/bikininjas/trading-ninja/actions/runs/42839370035).
Le WSL reste inaccessible et le go d'installation est attendu. Aucune modification
Supabase, aucun ordre réel. Le dump initial reste optionnel conformément à Seb ;
le constat économique défavorable et les preuves d'exploitation manquantes restent
des limites explicites, sans statut prêt déduit des tests.

---

## 2026-11-10 — Bundle WSL, constats de compte et restauration optionnelle vérifiés

Livraison de `deploy/` : cinq configurations privées séparées, lanceur imposant
PAPER et vidant les clés exchange, unités systemd avec file persistante, timer de
sonde, `Restart=no` moteur, Caddy loopback/TLS et installateur de release figée.
L'installation refuse services actifs, checkout modifié et configuration existante
différente ; elle ne démarre ni n'active aucun service. Les probes vérifient SQL,
empreintes, intentions et identité de modèle avant travail moteur. Le client CCXT
respecte maintenant le proxy et la chaîne de certificats de l'hôte.

Lecture privée Kraken vers 14:17 UTC : 9,37 EUR libres/total, aucun autre actif,
aucun ordre ouvert. Les frais ont été confirmés directement par `fetch_trading_fee` :
taker 0,80 %, maker 0,40 % par côté sur BTC/ETH/SOL. Pas de retrait permis,
restriction IP non annoncée. La faisabilité publique, avec 9,37 EUR hypothétiques
actifs, prudent 0,5 % et 5 pb/côté, refuse les trois paires au filtre de gain net.
Le risque prévu au minimum ressort à 1,96 / 2,35 / 2,62 % : aucune hausse de mandat
ou de capital n'est déduite de la lecture du solde. Preuve expurgée :
`docs/audits/2026-11-10/operational-readiness.json`.

Six séries REST publiques de 719 bougies clôturées sont figées localement dans
`state/readiness/recent-markets.json`, SHA-256
`2641411185fafef4f9ea8a847add249d81c2ad5df05545fcafcf9f48d25b0a84`.
Dernières ouvertures : 10 novembre 13:00 UTC en H1 et 08:00 UTC en H4. Elles
n'ont pas été écrites sur Supabase ; son historique cible reste à compléter.
Le protocole livré distingue exploration connue, rejeu mécanique, validation
prospective du LLM, coûts défavorables et faisabilité du capital réellement autorisé.

`database_backup.py create` puis `restore-test` ont réellement réussi avec les
clients PostgreSQL 17 natifs via deux conteneurs distincts : **50 relations**,
schéma, données, rôles, propriétaires, droits effectifs, RLS et extensions comparés.
Archive locale : `backups/local-qualification-20261110-04`, rapport
`restore-verification.json`. Les ACL implicites du propriétaire ont été normalisées
après une première comparaison rejetée ; la restauration n'est jamais déclarée
réussie sur un inventaire divergent. Cette preuve concerne uniquement les données
locales de recette, pas les données Supabase. Les clients natifs ne sont pas
installés dans le système cloud (sudo absent) ; les vrais clients PG17 des conteneurs
ont servi à la recette. La sauvegarde reste optionnelle selon la décision de Seb.

Vérification du lot : suite Python 3.13.17, **824 tests dont 43 SQL réussis** ;
golden identique, toujours -34,8828 EUR ; contrôle global vert (781 hors base,
43 ignorés, 31 Node, 13 migrations locales, drawdowns et index). Analyse statique
systemd en mode utilisateur sur chemins adaptés réussie, sans service installé.
`install-wsl-paper.sh --check` refuse correctement cet hôte : Ollama, Caddy et
systemd actif absents. L'installateur root et les probes sur le WSL n'ont pas été
exécutés. Aucun ordre réel, armement, modification de capital ou écriture Supabase.

---

## 2026-11-10 — Cible WSL et suppression du prérequis de dump initial

Seb choisit son WSL domestique, indisponible actuellement, et ajoutera la connexion
SQL sécurisée avant de donner le go d'exécution sur cette cible. Il demande de
retirer la sauvegarde complète des actions obligatoires parce que l'état de trading
est vide. Le dump complet initial n'est donc plus une porte bloquante du passage ;
la roadmap est modifiée selon cette décision, sans prétendre que la restauration
de Supabase a été réalisée. La base conserve historique de marché et réglages.

Le travail indépendant continue sur les fichiers de déploiement, les mesures en
lecture seule et l'outillage optionnel. Aucun accès au WSL, service cible installé
ou autorisation d'ordre réel n'est déduit de cette décision.

---

## 2026-11-10 — Préparation opérationnelle demandée, début du chantier

Seb demande de réaliser tout le nécessaire pour le passage au réel. La préparation
est autorisée ; aucun ordre réel ni armement n'est effectué dans ce chantier.
`master` récupéré sur `bd5dc7e`, propre. L'hôte accessible est un conteneur Debian 13
temporaire : PID 1 `tail`, systemd offline, aucun Ollama ni service applicatif.
Les secrets SQL, les clés OBSERVER et le webhook ne sont pas présents dans cet
environnement ; une cible persistante et la connexion SQL sécurisée ont été demandées.

La lecture Supabase confirme 78 608 051 octets, zéro ordre, zéro position ouverte,
zéro cycle et un historique arrêté au 4 novembre. La clé Kraken a été vérifiée
en lecture seule : droits de trading, pas de retrait, aucune restriction IP annoncée.
Le client CCXT doit respecter le proxy fourni : sans `trust_env`, sa lecture publique
échoue ici ; avec, GetApiKeyInfo répond. Début des fichiers d'exploitation et de
la qualification des accès, sans modification de la base cible.

---

## 2026-11-10 — Livraisons en attente : troisième lot R3 vérifié localement

La relecture finale relève un cas restant : la sonde connaît ses propres alertes
en attente, mais l'API et la sonde ignorent encore celles du surveillant après
résolution de l'incident. Début de la propagation d'un indicateur durable dans
le JSON d'observation existant, sans migration cible, pour supprimer ce faux vert.

**D-083 vérifiée.** L'indicateur est committé avant envoi et effacé seulement
après acquittement local, sur la même date d'observation. Une réponse ancienne
ne peut effacer l'attente d'une observation nouvelle. Champ absent/invalide =
UNKNOWN ; attente = ALERT même après résolution. La file vide ne prouve toujours
pas un canal réel jamais exercé. Le deuxième lot `a927cc8` a passé sa CI :
[42820279506](https://github.com/bikininjas/trading-ninja/actions/runs/42820279506).

Python 3.13.17, PostgreSQL 17 jetable : **803 tests réussis**, dont 41 SQL ;
scénario de panne webhook, résolution puis livraison après trois ouvertures de
la file vérifié ; contrat SQL d'acquittement tardif réussi. Golden identique,
toujours négatif ; Chromium vérifie l'affichage de l'attente, l'expiration et la
panne 503 simulée, avec captures desktop/mobile dans `/tmp/tn-r3-dashboard-final`.
`scripts/check.sh` entièrement vert : 762 tests hors base, 41 ignorés, 31 Node,
13 migrations locales, drawdowns et index. La suite distincte a exécuté les 41 SQL.
Pas de migration nouvelle, d'accès Supabase ni d'ordre réel. Le statut NO-GO et
les limites de délai de cycle et d'exploitation cible restent inchangés.

---

## 2026-11-10 — Heartbeat continu : second lot R3 vérifié localement

Le lot d'alertes durables est publié sur master `da76438`, référence distante
vérifiée ; sa CI a réussi ([42818549350](https://github.com/bikininjas/trading-ninja/actions/runs/42818549350)). Début du heartbeat du moteur sur une connexion distincte, avec lecture
par surveillant, sonde et API. Réutilisation de `bot_state.last_heartbeat_at` :
aucune nouvelle migration ni modification de la cible Supabase prévue.

**Second lot vérifié — D-082.** Heartbeat dix secondes, expiration trente secondes,
connexion distincte bornée, travail suspendu si le renouvellement échoue et
nettoyage conditionnel à la sortie. Les snapshots d'équité ne peuvent plus fabriquer
une preuve de vie. Sonde et API lisent directement le heartbeat et partagent leur
verdict ; un cycle échoué/incomplet ne vaut pas succès. Le navigateur invalide son
état sain à l'expiration source ou après échec d'actualisation.

Python 3.13.17, PostgreSQL 17 local jetable : **798 tests réussis**, dont 40 SQL.
Les nouveaux contrats exercent une veille active, un vrai SIGKILL du processus
heartbeat, la destruction réelle de sa session SQL, le nettoyage sans effacement
d'un successeur et l'absence de renouvellement par un snapshot financier. La preuve
d'expiration après SIGKILL avance l'horloge du lecteur de 31 secondes ; ce n'est
pas une mesure de délai réel sur la cible. Le golden est inchangé (-34,8828 EUR).
Chromium + Playwright : expiration de preuve et réponse 503 simulée sans faux vert,
recette desktop/mobile réussie, captures dans `/tmp/tn-r3-dashboard`.
`scripts/check.sh` entièrement vert : 758 tests hors base, 40 ignorés, 31 Node,
13 migrations locales conformes, drawdowns et index vérifiés. La suite distincte
ci-dessus a bien exécuté les 40 contrats SQL. Diff relu, sans erreur d'espacement.

Limite conservée : un heartbeat prouve la vie de l'event loop, pas la progression
de toute attente asynchrone ; le délai de cycle bloqué reste dix minutes. La
recette d'une alerte critique en 60 secondes sur la cible, les services, le canal
réel, la synchronisation des horloges et la sauvegarde/restauration sont ouverts.
Les conditions économiques restent insuffisantes ; statut NO-GO inchangé. Aucun
ordre réel, démarrage du moteur de trading ou accès Supabase pendant ces lots.

---

## 2026-11-10 — Reprise : alertes durables et vie du moteur, lot commencé

`master` récupéré et checkout synchronisé sur `0e34d43`. Sa CI a réussi :
[run 42785598921](https://github.com/bikininjas/trading-ninja/actions/runs/42785598921).
La file des alertes est encore en mémoire ; les cycles ne prouvent pas la vie du
moteur entre deux clôtures. Début de la correction R3, avec essais de panne locaux.
Le venv historique est en Python 3.15.2 ; Python 3.13.17 est installé séparément
pour les vérifications qualifiées. Aucun service cible ni canal réel validé,
aucune nouvelle migration cible ni activation LIVE.

**Premier lot vérifié — D-081.** Files SQLite privées séparées pour surveillant
et sonde, commit avant persistance SQL/envoi HTTPS, acquittement après réponse,
identifiants stables, récidives conservées, exclusion concurrente. Une panne SQL
initiale peut être notifiée et une alerte échouée survit à la résolution et au
redémarrage. La sonde reste en alerte si une livraison attend malgré le retour SQL.

Python 3.13.17 avec `requirements.lock`, PostgreSQL 17 jetable local :
`TN_TEST_DATABASE_URL=… pytest --postgres-test-url …` → **773 réussis**, dont
36 contrats SQL ; `backtest.py replay` identique sans bless ; `scripts/check.sh`
entièrement vert (737 hors base, 31 Node, 13 migrations locales et drawdowns).
Le test d'arrêt brutal exécute réellement SIGKILL puis rouvre la file sur disque.
Les essais de processus/serveurs ont été exécutés hors du bac à sable qui les
bloquait. Le golden conserve son résultat négatif : -34,8828 EUR sur ce jeu figé ;
la régression n'est pas une qualification économique.

Aucun accès Supabase dans ce lot, aucune migration nouvelle. Les volumes durables,
la réception humaine, le canal réel et les délais cible restent à qualifier.

---

## 2026-11-10 — Vérification de reprise sur la cible, en lecture seule

Vers 08:41 UTC, les 13 empreintes du registre `schema_migrations` concordent
avec les fichiers du dépôt. L'historique BTC/EUR, ETH/EUR et SOL/EUR disponible
en base s'arrête au 4 novembre ; il comporte respectivement 113 899, 97 407 et
47 041 bougies H1, ainsi que 28 637, 24 597 et 11 793 bougies H4. La continuité
et la couverture récente restent à qualifier avant toute mesure économique.

La base compte zéro cycle de décision capturé, sept signaux historiques et zéro
position clôturée : elle ne fournit pas de série d'exploitation validante. L'advisor
Supabase ne rapporte que 41 notices INFO RLS sans policy, déjà justifiées pour ces
tables privées ; ces notices ne prouvent pas à elles seules les droits effectifs.
Aucune écriture ni export de données privées n'a été effectué sur la cible.

Sur une copie fraîche du dépôt et PostgreSQL 17 local jetable, `scripts/check.sh`
est entièrement vert : 729 tests sans base, 36 ignorés, migrations et drawdowns
vérifiés localement, 31 tests Node et index conformes. La suite distincte avec
`--postgres-test-url` a exécuté les 765 tests, dont les 36 contrats SQL.

---

## 2026-11-10 — Sonde externe du surveillant R3

Une sonde séparée signale la disparition du surveillant, les incidents et une
lecture SQL inconnue. Elle lit la base sans modifier d'état financier et notifie
via un webhook configuré hors ligne de commande. Tests : **765 réussis**, dont
36 contrats PostgreSQL locaux, avec lecture réelle d'une observation jetable.
Son installation, le canal et le contrôle externe de son propre fonctionnement
restent à qualifier ; elle ne prouve pas seule la vie du moteur entre les cycles.
Décision : D-080.

---

## 2026-11-10 — Diagnostic public de faisabilité R4

Le diagnostic lit les marchés publics sans clé ni fichier de configuration, utilise
les coûts et l'arrondi du stop, refuse les bougies H4 périmées ou trouées et ne
présente plus les stops structurels comme mesurables par ATR. Sa portée reste
mécanique ; il ne remplace ni le pare-feu ni la validation économique.

Python 3.13.17 et PostgreSQL 17 jetable : **754 tests réussis**, dont les 35
contrats PostgreSQL. Le golden a réussi sans modification. Sur données publiques
Kraken vers 08:38 UTC, avec 9,37 EUR de capital actif **hypothétique**, profil
prudent, frais 0,80 % et glissement 5 pb par côté, BTC/EUR, ETH/EUR et SOL/EUR
échouent au scénario de gain net minimal. La fraîcheur source du dernier prix et
les frais réels du compte ne sont pas établis ; cette mesure ponctuelle ne valide
pas la stratégie. Aucun compte consulté, ordre ou changement de budget. D-079.

---

## 2026-11-10 — Budget prévu LIVE et plafond absolu de position

Le dimensionnement LIVE inclut les coûts prévus et ne relève plus le risque pour
atteindre le minimum exchange. Le plafond absolu de position s'applique aussi au
petit compte. Le chargement de la configuration reste possible pour gérer les
positions existantes et les urgences. Les frais et pertes restent des estimations.

Python 3.13.17 et PostgreSQL 17 jetable : migrations 0001–0013 et vérification
réussies ; suite complète **749 tests réussis**, dont les 35 contrats PostgreSQL.
Le golden de régression a été rejoué sans modification. Aucun accès à Supabase ni
ordre réel n'a été nécessaire pour cette vérification. Décision : D-078.

---

## 2026-11-10 — Fiabilisation des alertes : début du lot R3

Le surveillant réessaie une notification échouée à chaque observation, même si
l'incident est résolu avant livraison. La file reste en mémoire : une sonde externe
et la recette d'un canal réel restent indispensables.

Vérification avec Python 3.13.17 et requirements.lock : 711 tests Python réussis,
35 contrats PostgreSQL ignorés faute de base locale demandée ; 31 tests Node réussis.
Les nouveaux tests couvrent le nouvel essai après résolution et la déduplication.

---

## 2026-11-10 — Dossier de preuves des correctifs et du déploiement SQL

Les deux rapports séparés sont regroupés ici. Les dates, limites de sauvegarde,
commits et critères restent ceux des opérations effectuées.

<a id="correctifs-pre-go-live"></a>

### Suivi des corrections pré go live — 10 novembre 2026

La base de l’audit reste le commit 39db447. Ses reproductions et snapshots sont
historiques : leurs assertions décrivent le défaut de cette version. Les nouveaux
contrats de non-régression se trouvent dans les tests backend, et imposent désormais
le comportement corrigé. La qualification du réel reste celle de [Roadmap](ROADMAP.md).

| Lot | Corrections | Preuves / publication |
|---|---|---|
| 1 | A02 kill-switch sans mutation exchange, A09 migration de maintenance privée, refus de promotion PAPER/LIVE par surcharge | 698 Python, 31 Node ; master `7fe2683`, SHA distant vérifié |
| 2 | A01 compte live relu avant dimensionnement final, A08 clôtures attendues/ticker daté, A04 raison HALT, A05 âge des coûts, A10 fills annulés partiels | 703 Python ; master `8cf3b92`, SHA distant vérifié |
| 3 | A03/D01 journal durable et identifiants avant envoi, UNKNOWN bloquant, reprise et verrou financier commun, fills cumulatifs/idempotents, protection du reliquat et IDs de stops, A07 sonde validate-only | Suite 731 puis contrat durable supplémentaire, 732 collectés ; master `f2a2785`, SHA distant vérifié |
| 4 | A06 autorisation durable atomique avec permission et état, révision conservée ; fenêtre H1 et continuité vérifiées avant entrée, prix sans horodatage refusé ou fondé sur un trade public daté de moins de 5 secondes, quota inconnu explicite, dépendances figées et CI | 738 Python dont 31 SQL, 31 Node, navigateur ; master `ed0a750`, SHA distant vérifié |
| 5 | Rapport panic durable conservé, pertes consécutives non réinitialisées, snapshot cash interdit avec reliquat, frais du fill non suivi conservés | 740 Python puis 14 contrats ciblés dont un SQL ajouté : 741 collectés ; master `50b4304`, SHA distant vérifié |
| 6 | Arrêt brutal réel d’un processus sur PREPARED/ACKNOWLEDGED/FILLED, exclusion concurrente, HALT immédiat et reprise bloquée, reçus durables après reconnexion | 744 Python dont 35 PostgreSQL passés, avec 3 contrats d’arrêt brutal réel ; master `24a449c`, CI réussie (42772119512) |
| 7 | Application Supabase 0010–0013 après autorisation, contrôles distants et intégrité | Treize empreintes conformes ; master documentaire `b032e83`, CI réussie (42774443151) ; preuve de déploiement liée ci-dessous |

La CI cible Python 3.13.17, disponible via uv, sur un environnement installé depuis
`requirements.lock`. Le Python système et l’ancien interpréteur de travail ne sont
pas remplacés. Les captures de cycle restent liées à leur environnement de calcul ;
un changement de Python n’autorise pas le rejeu d’un paquet incompatible.

La suspension bloque les nouvelles **autorisations** d’achat. Une intention déjà
préparée durablement peut finir ; elle est rapprochée avant tout nouvel envoi.
Le kill-switch conserve les stops ; la liquidation est une commande distincte.

#### Cible et qualification restantes

Seb a explicitement autorisé les migrations le 10 novembre, puis les exports et
sauvegardes. Les migrations 0010–0013 ont été appliquées sur trninja et les treize
empreintes vérifiées. Écritures/rollback, droits fermés et intégrité des réglages
et de l’historique contrôlés. La préparation/restauration était ciblée sur le schéma
et les fonctions ; la sauvegarde complète reste à qualifier.
Voir [Preuve Supabase](JOURNAL.md#deploiement-supabase).

La CI GitHub du lot 4 a réussi : [run 42771455250](https://github.com/bikininjas/trading-ninja/actions/runs/42771455250),
Python/SQL/Node/index/navigateur sur `ed0a750`. Chaque nouveau commit doit
repasser le workflow ; les protections de branche restent à qualifier séparément. De même, les
pannes simulées ne remplacent pas la recette opérateur sur la cible, les tests
multi-processus de toute la matrice d’interruption, l’installation du surveillant,
le canal d’alerte réel, la rétention et la validation économique.

Aucun ordre réel, augmentation de budget, installation de clé, armement live ou
canary n’est autorisé par ces corrections. Les durées PAPER et de stabilisation
réelle du plan ne sont pas réputées acquises.

<a id="deploiement-supabase"></a>

### Migrations Supabase — 10 novembre 2026

Projet `trninja` (`sugbashfjondgmlejpnl`), PostgreSQL 17.11.0.011.
Autorisation explicite de Seb pour les migrations, puis pour les exports et sauvegardes.
Source : master `24a449c`. Les migrations existantes n’ont pas été modifiées.

#### Application et contrôles

Les empreintes 0001–0009 de la cible correspondaient au dépôt. Les migrations
0010–0013 ont été appliquées dans l’ordre via le connecteur Supabase ; chacune
inclut son inscription atomique dans `public.schema_migrations`. Le registre
Supabase contient aussi les quatre applications datées. Les treize empreintes
applicatives concordent avec master après application.

| Migration | Registre Supabase | Résultat |
|---|---|---|
| 0010_capital_ledger | 20261110071316 | Appliquée |
| 0011_insights_and_controls | 20261110071327 | Appliquée |
| 0012_private_maintenance | 20261110071340 | Appliquée |
| 0013_durable_executions | 20261110071350 | Appliquée |

- 44 relations, 6 vues, 16 partitions des deux journaux critiques.
- RLS présente sur toutes les tables publiques ; aucune lecture/écriture de table
  ou vue autorisée à `anon`/`authenticated`.
- Aucune fonction privilégiée publique exécutable par ces rôles ; six vues en
  `security_invoker`. Les nouveaux index et colonnes sont présents.
- Test distant des écritures critiques et de l’unicité monoposition réussi,
  transaction entièrement annulée. Appels réels de maintenance refusés aux deux
  rôles exposés ; borne de 24 mois vérifiée.
- Aucun ordre ni position avant/après. Les trois réglages existants et les
  **323 374 bougies** conservent exactement leurs empreintes avant/après.
- Advisor sécurité : les avertissements EXECUTE ont disparu. Restent 41 notices
  INFO « RLS sans policy » : les tables sont privées et les droits publics fermés.
  [Explication Supabase](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy).

Preuve structurée sans contenu financier :
[supabase_migrations.json](audits/2026-11-10/supabase_migrations.json).

#### Sauvegarde : portée exacte

La revue automatique a initialement refusé un export global de tables privées,
avant l’autorisation explicite d’export. La préparation a donc conservé les
définitions de fonctions, ACLs, options des vues et empreintes de données, sans
exporter les contenus privés. Positions et ordres étaient vides ; les migrations
sont additives et ne réécrivent pas les réglages ni l’historique marché.

Le schéma 0001–0009 et les fonctions sauvegardées ont été restaurés sur un
PostgreSQL 17 local séparé, puis les quatre charges de migration exactes rejouées.
`db_migrate.py verify` y a réussi avant l’application distante.

Cette préparation ciblée **ne constitue pas une sauvegarde complète de la base**.
La sauvegarde complète, sa conservation hors machine et sa restauration avec les
données restent à qualifier en R3. Les autorisations nécessaires sont désormais
accordées ; elles ne constituent pas une preuve d’exécution de cette recette.

Le déploiement des services, la surveillance et la qualification économique
restent ouverts dans [Roadmap](ROADMAP.md). Aucun ordre réel, démarrage de
moteur LIVE, suppression de données ou hausse de budget n’a été effectué.

## 2026-11-10 — Lot 9 : README à trois liens et six documents fusionnés

README racine limité à trois liens. Fusion des deux roadmaps, du guide dashboard,
des rapports de corrections/déploiement, du profil progressif et des briefs livrés
dans leurs références uniques ; conservation des critères et besoins ouverts.
Huit documents principaux restent dans docs/ au lieu de quatorze. Les besoins
C-01 à C-07 et les qualifications I-01 à I-10 sont dans ROADMAP.md ; les seuils
R2–R7 ont été comparés au plan d’origine. L’outil check.sh contrôle désormais
les huit portes R0–R7 ; son empreinte dans l’index a été régénérée.

Vérification réelle : 41 liens relatifs valides ; README à trois liens ;
`bash scripts/check.sh` entièrement vert sur une base locale jetable : 709 Python
hors contrats opt-in, 31 Node, migrations locales et drawdowns contrôlés. Les
35 contrats SQL opt-in n’ont pas été exécutés par ce passage. Aucun code moteur
ni donnée Supabase modifié. Commit/push master avec comparaison du SHA distant.

## 2026-11-10 — Lot 8 : documentation consolidée et documents remplacés retirés

Retrait de AMELIORATIONS_2026-11-09.md et du rapport narratif pré go live,
remplacés par le suivi des corrections, la preuve Supabase et GO_LIVE.md. Les
preuves historiques gardent un index et des liens Git datés ; les besoins non
réalisés deviennent C-01 à C-07. ROADMAP.md décrit l’état courant ; KRAKEN.md,
installation, architecture, observations et dashboard sont alignés sur le code.
D-075 remplace la conservation de l’ancienne liste prévue dans D-072.

Vérifié : 70 liens relatifs sans cible manquante, cinq aides CLI cohérentes,
744 tests collectés, CODE_INDEX.md à jour et diff sans erreur d’espaces. Aucun
changement applicatif ni de base ; les tests complets n’ont pas été relancés
localement pour ce changement documentaire. CI de la base b032e83 verte (42774443151).
Commit/push master avec comparaison du SHA distant.

## 2026-11-10 — Lot 7 : migrations appliquées sur Supabase trninja

Après autorisation explicite de Seb, application via le connecteur des migrations
0010–0013 du master 24a449c, avec historique applicatif atomique et quatre entrées
Supabase datées. Treize empreintes conformes ; 44 relations, 6 vues, 16 partitions.
Écritures critiques, unicité, refus anon/authenticated et borne de maintenance
testés sur cible, puis rollback complet. Réglages et 323 374 bougies inchangés.
Les WARN des fonctions privilégiées ont disparu ; 41 INFO RLS sans policy sont
intentionnelles pour les tables privées sans droit public.

Le premier export global a été refusé par la revue automatique avant l’autorisation
d’export donnée ensuite. Préparation limitée aux définitions et empreintes ;
restauration locale du schéma et des fonctions suivie des charges exactes de migration validée.
Aucune sauvegarde complète des données n’est revendiquée. Aucun ordre réel ni
suppression. Preuves : DEPLOIEMENT_SUPABASE_2026-11-10.md et JSON lié.

## 2026-11-10 — Lot 6 : interruptions de processus vérifiées

Contrats sur PostgreSQL jetable, avec un interpréteur enfant distinct tué
après persistance d’un reçu. Aucun client exchange ni ordre réel.
PREPARED/ACKNOWLEDGED/FILLED survivent ; verrou exclusif libéré à la mort,
HALT persistant pendant le verrou et reprise refusée tant que le reçu reste ouvert.
Suite complète : **744 passed en 17,74 s**, dont 35 PostgreSQL ; golden inchangé.
CI GitHub du lot 4 réussie (run 42771455250), lot 5 encore en cours à cet instant.

## 2026-11-10 — Lot 5 : compte rendu des liquidations durables — master 50b4304

Relecture complémentaire du chemin panic : conserver les reçus retournés
à l’opérateur et les pertes comptabilisées, sans valoriser un reliquat comme zéro.
Vérification : suite complète 740 passed, puis contrat SQL de frais non suivis
avec idempotence et tests panic/golden : 14 passed (741 tests collectés au total).

## 2026-11-10 — Lot 4 : autorisation atomique et qualification continue — master ed0a750

Autorisation durable d’achat sérialisée avec la permission d’entrée et l’état ;
révision enregistrée avant envoi. Quota inconnu jamais vert, URL Ollama normalisée,
CI Python/SQL/Node/navigateur et environnement de dépendances épinglé.
Vérification du lot 4 : 738 tests Python dont 31 PostgreSQL locaux passés,
31 Node et navigateur bureau/mobile vérifiés. Autorisation SQL atomique testée
avec permission suspendue ; quota UNKNOWN testé. Prix sans heure source refusé,
repli sur un trade public récent contrôlé ; une pause ne remplace plus un HALT.
Le runtime de livraison est qualifié sur Python 3.13.17, disponible publiquement
via uv ; l’ancien interpréteur de travail 3.15.2 et le Python système sont conservés.

## 2026-11-10 — Lot 3 : exécutions durables et coordination — master f2a2785

Portage sélectif du journal d’ordres, rapprochement et verrou commun depuis les
correctifs locaux, avec nouvelle migration 0013 ; capital et observations conservés.
Fills partiels cumulatifs dédupliqués, protection du reliquat, IDs de stops conservés,
sonde exchange validate-only et reprise interdite en présence d’une intention inconnue.

Vérifié sur PostgreSQL 17 : rollback des reçus, comptabilité
cumulative et unicité des fills, cas timeout et pagination. Suite générale 731
passed puis contrats complémentaires durables vérifiés (732 tests collectés). Aucune migration
appliquée sur Supabase ; l’autorisation explicite reste en attente.

## 2026-11-09 — Lot 2 : compte courant, données et recherche — master 8cf3b92

Compte exchange resynchronisé avant chaque évaluation finale, clôture attendue
obligatoire, timestamp ticker contrôlé lorsqu’il est fourni, raison HALT préservée,
coût revalidé au choix et fills partiels annulés inclus dans les diagnostics.

Vérification : 703 tests Python dont 26 PostgreSQL locaux, golden inchangé.
La nouvelle garde refuse aussi un achat suspendu pendant l’écriture SUBMITTED.
Lot 2 terminé et destiné à un push master distinct.

## 2026-11-09 — Corrections pré go live par lots (en cours)

Demande explicite : corriger les constats et pousser chaque étape sur master avec
vérification du SHA distant. Lot 1 : isolation PAPER du kill-switch et maintenance
SQL privée (0012), conservation des preuves et du plan. Pas d’activation live.

Lot 1 vérifié : 698 tests Python dont 25 PostgreSQL locaux, 31 Node ; golden
inchangé. La migration 0012 révoque les droits PUBLIC et borne les mois de
maintenance ; les tests anon/authenticated sont négatifs. Le kill-switch ne
contacte plus Kraken et maintient la gestion d’une position ouverte. Le broker
refuse une promotion PAPER vers LIVE par surcharge de mode. Application distante
refusée par la revue automatique, autorisation explicite demandée à Seb ; cible
non modifiée. Le push est vérifié par comparaison du SHA distant.

## 2026-11-09 — Roadmap unique vers le go live définitif

Demande de Seb : une séquence unique, précise et vérifiable jusqu’à l’exploitation
réelle durable. Rédaction du plan, critères de passage, responsabilités, règles
NO-GO et marche arrière. Aucun correctif applicatif ni activation dans cette étape.

**Livré** : [Roadmap](ROADMAP.md), huit étapes R0–R7 avec travaux, preuves,
responsabilités et NO-GO. Protocole proposé : recette cible de 14 jours ET
20 cycles ; au moins 100 trades simulés avec validation hors calibration ;
canary d’au moins trois allers-retours ; stabilisation de 30 jours ET dix trades
réels, sans hausse automatique du risque ou du budget. La faisabilité des 9,37 EUR
est un prérequis bloquant, pas une raison de relâcher les limites.
Les anciens parcours sont remplacés par un renvoi unique. Le go live définitif
reste une décision explicite, sans promesse de date ni de rentabilité.

**Vérifié** : liens locaux, présence des huit étapes et de leurs critères,
cohérence des renvois et `git diff --check`. Aucun test métier relancé pour ce
changement exclusivement documentaire.

## 2026-11-09 — Revue technique pré go live : NO-GO confirmé

Audit de la version publiée `master` 39db447. Le checkout local `work` reste intact :
il contient d’autres correctifs non intégrés et une migration 0010 incompatible
avec celle du master. Aucune fusion implicite et aucun ordre réel. Vérification
par relecture, tests et reproductions isolées ; un succès de test ne vaut pas
qualification du déploiement ni preuve économique.

**Vérifié** : 671 tests hors base + 24 contrats PostgreSQL 17 locaux, soit
**695 passed**, un warning Starlette ; **31 Node** ; golden identique sans bless
et navigateur desktop/mobile vérifié. Les onze migrations s’appliquent depuis zéro ;
`db_migrate.py verify` → 43 relations, 6 vues, 16 partitions, écritures annulées.
Le premier essai SQL sur 55433 a été refusé par six fixtures imposant 55432 ; base
recréée sur 55432, suite complète ensuite réussie, sans modification des gardes.

**Contre-exemples** : huit reproductions mémoire et deux SQL en rollback. Appel
cancel exchange possible en PAPER ; revalidation live repassant de 600 à 1 000 EUR
d’équité ; reliquat 0,6 sans protection après vente partielle de 0,4 ; données
marché âgées de 20 jours acceptées ; sonde marquant un timeout comme succès ; HALT
permanent en simulation ; coût périmé admissible ; suspension après autorisation
finale ; fonction privilégiée callable par anon ; fill partiel annulé omis des
diagnostics. Aucun échange avec Kraken dans ces essais, doubles uniquement.

**Cible Supabase `trninja` lue sans écriture** : neuf migrations dont les checksums
concordent, **0010 et 0011 absentes**. RLS et droits de tables privés confirmés ;
`ensure_partitions(integer)` reste SECURITY DEFINER et exécutable via les droits
PUBLIC hérités par anon/authenticated. Son exécution n’a été reproduite que sur
la base jetable, transaction annulée. Heartbeats cible NULL ; disponibilité des
services non établie. Les avis sur `rls_auto_enable()` sont distingués : c’est une
fonction event_trigger, pas une preuve d’invocation RPC ordinaire.

**Livrable** : [audit priorisé historique](https://github.com/bikininjas/trading-ninja/blob/b032e83/docs/AUDIT_PRE_GO_LIVE_2026-11-09.md), sources, scripts,
résultats synthétiques et portes G0–G6. Aucun correctif métier, aucune migration
cible et aucun armement. Les défauts bloquants restent ouverts ; cette entrée
achève la revue, pas la qualification du passage en réel.


## 2026-11-09 — Dix briefs implémentés et vérifiés localement (D-073)

Travail dans un checkout issu de `master` 96b3a9d, avec profil progressif et capital
par paliers conservés. Les modifications applicatives locales des sessions
antérieures restent préservées dans leur checkout. Implémentation des dix périmètres,
par défaut en observation/papier pour la recherche, sans réglage live ni ordre réel.

**Livré** : capture et rejeu du véritable runtime, diagnostics de trade, permission
d’entrée persistante, politiques immuables, révisions de réglages, expériences
indépendantes, coûts et classement, parcours avant/après LLM, surveillant séparé
et cohortes de confiance. Pool API et liste blanche du proxy, interface française,
TOTP à la réautorisation/adoption et documentation d’exploitation complètent le socle.
La migration 0011 est nouvelle ; aucune migration appliquée n’a été modifiée.

**Preuves exécutées** :

- Suite complète : `TN_TEST_DATABASE_URL=<base locale> python -m pytest -o addopts='' -q --postgres-test-url <base locale>` → **695 passed**, dont 24 PostgreSQL ; un avertissement de dépréciation Starlette/httpx.
- `python scripts/db_migrate.py verify` → schéma conforme, **43 relations, 6 vues, 16 partitions**, RLS/droits privés vérifiés et écritures annulées ; onze migrations locales sans dérive.
- `node --test test/*.test.js` → **31 passed**.
- `python scripts/check_dashboard_browser.py /tmp/tn-insights-browser-final` → capital, suspension/réautorisation TOTP, rejeu et diagnostics vérifiés ; desktop/mobile sans erreur JavaScript ni débordement.
- CLI `insights.py replay` → **IDENTICAL** ; `experiment` → deux portefeuilles hors ligne sans erreur, données synthétiques uniquement.
- `DATABASE_URL=<base locale> bash scripts/check.sh` → **TOUT EST VERT** : 671 tests hors base, 24 contrats SQL collectés opt-in, 31 Node, migrations, drawdowns, documentation et index cohérents.
- Lint des nouveaux modules d’observation/API/CLI/tests → aucune erreur F ; index du code régénéré. Golden inclus dans la suite, fixture inchangée, aucun bless.

**Cas couverts** : capture SQL JSONB puis rejeu exact, cycles suivants avec réglages
déjà appliqués et identité des poids, altération/refus de paquet, protection maintenue
malgré quota, suspension pendant inférence, revalidation du prix final, classement
observé contre sélection papier, fills partiels descriptifs et frais inconnus,
portefeuilles causaux isolés, commandes d’incident dédupliquées, observations périmées,
conflits de révision, rôles SQL privés et 24 lectures API simultanées.

**Limites** : aucun déploiement cible, clé/canal réel de surveillance ou politique de
rétention installé. Les labels statistiques, mesure hors calibration et défauts live
B-03/B-04/B-05 restent bloquants. Le code local antérieur est préservé dans son
checkout ; aucune activation ni ordre réel n’a été envoyé. Guide et portes go live
mis à jour, sans déclarer une rentabilité ni une exploitation validée.



## 2026-11-09 — Nettoyage documentaire et dix briefs techniques (D-072)

**Réalisé** : suppression des trois spécifications d'origine périmées et du handoff
D1 remplacé. Leurs choix et mesures utiles restent dans les décisions et le journal.
Conservation de l'audit `AMELIORATIONS_2026-11-09.md` et de `PROGRESSION.md`, qui
portent encore des limites actives. Rédaction des dix propositions I-01 à I-10,
actualisation des instructions de reprise et des renvois.

**Périmètre** : documentation uniquement, sur le `master` distant `77092c6` ; aucune
implémentation de ces propositions et aucune modification applicative. Les travaux
locaux non commités des sessions précédentes sont conservés dans leur espace initial.

**Validation** : `python /tmp/verify_trading_docs.py <worktree>` → 15 documents,
43 liens locaux valides, dix briefs complets avec critères de validation, IDs de
roadmap uniques et différences exclusivement Markdown. `git diff --check` → code 0.
Les fichiers applicatifs et migrations sont identiques au `master` de départ.
`scripts/index_codebase.py --check` → index à jour. Aucun test métier ni
déploiement exécuté pour ce changement documentaire.

## 2026-11-09 — Capital protégé et paliers vérifiés (D-070)

Trois enveloppes et nouveau surplus réalisé, réserve immédiate, paliers bornés,
comptabilité atomique des clôtures, reprise sans revente, frais partagés, curseur
papier avec rejeu des bougies manquées, panic papier et comparatif H4 alignés.
La migration 0010 reste à appliquer sur la base de déploiement. Aucun ordre réel,
aucun secret ni réglage local existant changé.

**Vérifié** : 643 tests Python dont 6 contre PostgreSQL 17 jetable local ; 26 tests
Node ; golden identique sans bless ; comparatif hors ligne ; dix migrations
appliquées par le coureur officiel sur une seconde base locale vide. Chromium
bureau/mobile affiche les trois enveloppes sans erreur JS ni débordement horizontal.
L'erreur préexistante `resetButton` avant initialisation est corrigée. Le contrôle
global passe sur les bases locales ; seule alerte : AGENTS.md conserve son compteur
historique à 603 tests. Les contrats
SQL opt-in sont comptés comme collectés dans le contrôle documentaire lorsqu'ils
sont sautés faute de base locale. Index régénéré et diff vérifié.

La fenêtre reste sans trade à 9,37 EUR, et perdante lorsqu'elle trade. Aucun
avantage statistique démontré ; le mode progressif demeure papier uniquement.

## 2026-11-09 — Démarrage du durcissement du capital (2.17)

Autorisé : rendre la progression par petits paliers solide, sur la branche de la
PR #1. Réserve protégée, cagnotte, surplus réalisé et reprises après interruption
sont traités ensemble ; aucune activation live ni migration de la base déployée.
Validation à compléter par les tests et une base PostgreSQL locale.

## 2026-11-09 — Relecture documentaire de la PR #1

Mise à jour de l'architecture sur BUY/SELL/HALT, du point d'entrée et des étapes
1.1, 1.6 et 1.7 de la roadmap : Kraken remplace Binance comme référence courante,
les chemins live et de réconciliation existent mais leur validation réelle reste
à faire. Les anciennes mesures du journal sont conservées comme historique.
`PROGRESSION.md` décrit désormais le défaut reproduit de reprise après persistance
du stop et avant journalisation du signal ; cette mise à jour ne corrige pas le code.

**Vérifié** : relecture contre `app.main`, `verify_key_permissions()`, l'orchestrateur
et les commandes de réconciliation ; `git diff --check` et index documentaire à jour.
Documentation uniquement, aucun réglage ni schéma modifié, aucun ordre réel.

## 2026-11-09 — Objectif de progression modeste (D-069)

Demande : préserver le petit capital, rechercher une progression nette de frais
dans la durée et laisser de la place aux mouvements gagnants. Travail en papier,
sans activation live ni modification des secrets. Profil papier `progressif`,
perte prévue frais compris, trailing partagé runtime/rejeu, revalidation du sizing,
valorisation des positions en cours et comparaison de budgets. Le golden charge
sa configuration figée retrouvée par son empreinte : aucune décision ni métrique
historique modifiée. Voir `PROGRESSION.md` pour les règles et la mesure courte.

**Vérifié** (Python 3.12.14 disponible ici ; 3.15.2 prescrit non disponible) :

```text
cd backend && .venv/bin/python -m pytest          → 617 passed
cd backend && .venv/bin/python scripts/backtest.py replay → identique au golden
cd backend && .venv/bin/python scripts/compare_budgets.py → 12 scénarios
cd dashboard && npm test                         → 26 passed via le contrôle global
backend/.venv/bin/python scripts/index_codebase.py --check → à jour
bash scripts/check.sh → échec uniquement sur verify_drawdowns : base non configurée
```

Le contrôle global a réellement exécuté `node --test test/*.test.js` (même commande
que `npm test`). L'avertissement AGENTS.md à 603 tests est conservé sans éditer ce
fichier. Aucun accès à la base déployée ni mesure multi-années ; aucune rentabilité
validée. Sur la courte fenêtre mécanique, à 9,37 EUR le nouveau profil ne trade
pas ; à 50 EUR il prend un trade perdant de 0,25 EUR (0,5 %), contre 0,9497 EUR en
micro. Aucun fichier `.env` existant ni réglage déployé n'a été modifié.

## 2026-11-05 · 11:00 — Control plane étendu : kill-switch, réconciliation, télémétrie, audit LLM (D-068)

**Fait** : audit puis implémentation des lacunes du dashboard et du backend. Trois
nouvelles routes de contrôle (`/api/control/kill-switch`, `/circuit-breaker/reset`,
`/reconcile`), télémétrie (`/api/system/health`), position enrichie
(`/api/portfolio/position`), métriques avancées et ventilation du capital dans
`/api/stats`, inspection du prompt LLM (`/api/history/llm_signals/{id}/prompt`),
modale panic à double garde, badges de santé et KPIs dans le dashboard.

**Vérifié**
```
cd backend && .venv/bin/python -m pytest -q -o addopts=""  → 603 passed
cd dashboard && node --test test/                          → 26 passed
bash scripts/check.sh                                     → TOUT EST VERT
```
603 tests = 593 + 10 tests API. Aucun fichier hors lab/tests/docs/backend/dashboard.
`TRADING_MODE=paper`, live verrouillé, aucun ordre réel.

## 2026-11-05 · 09:30 — Dual momentum : drawdown réduit, cible de 25 % non atteinte (D-067)

**Fait — filtre absolu.** `app/backtest/rotation.py` et `scripts/lab_rotation.py`
acceptent `--abs-filter none|ema200|roc60|dual`. Le classement relatif 30/60 D1 choisit
le leader **avant** le filtre ; si le leader échoue (sous EMA200, ROC60 négatif, ou les
deux), l'allocation passe à 100 % CASH — jamais au deuxième du classement. Les frais
sont comptés par transaction : CASH → CASH = 0, crypto → CASH = 1 côté, CASH → crypto
= 1 côté, crypto → crypto = 2 côtés. `--summary-table` affiche le comparatif ; la
sortie détaille aussi le temps en cash, les rotations vers cash/crypto et la ventilation
annuelle. 12 tests unitaires.

**Mesuré — 16 scénarios (4 filtres × 2 cadences × 2 frais), 2021-11 → 2026-11, 1 762 D1.**
```
cd backend && .venv/bin/python scripts/lab_rotation.py --months 60 \
  --fees-bps 25,80 --cadences 7,14 --abs-filter dual --summary-table --verbose
# rejouer avec --abs-filter none, ema200, roc60
```
| filtre | cadence | frais | retour | DD max | rotations | cash |
|---|---:|---:|---:|---:|---:|---:|
| none | 7 j | 25 pb | −1,22 % | 77,41 % | 54 | 0,0 % |
| none | 14 j | 25 pb | −26,24 % | 79,68 % | 48 | 0,0 % |
| ema200 | 7 j | 25 pb | +78,96 % | 62,18 % | 49 | 49,7 % |
| ema200 | 14 j | 25 pb | +95,14 % | 63,18 % | 38 | 50,1 % |
| roc60 | 7 j | 25 pb | +13,00 % | 71,51 % | 60 | 39,3 % |
| roc60 | 14 j | 25 pb | −6,31 % | 70,21 % | 43 | 39,7 % |
| dual | 7 j | 25 pb | +86,00 % | 64,55 % | 47 | 56,4 % |
| dual | 14 j | 25 pb | **+125,56 %** | **54,46 %** | 32 | 56,4 % |

À 80 pb, `dual` 14 j reste à +71,33 % mais son DD monte à 60,20 % ; les autres
scénarios à 80 pb sont dans `docs/BACKTEST.md`. Buy & hold même fenêtre : BTC +69,7 %,
ETH −39,6 %, SOL −44,4 %.

**Diagnostic.** Le filtre absolu fait bien son travail en 2022 : `dual` 14 j/25 pb passe
**96,1 % de l'année en cash** (14 jours investis, 347 en cash) et bloque le bear market.
Le drawdown maximal vient de **2024** : pic à 4 674,34 EUR le 2024-04-01, creux à
2 128,82 EUR le 2024-08-06, −54,46 %, avec seulement 19,2 % de cash cette année-là. La
porte EMA200 hebdomadaire sort trop tard pendant la chute SOL/ETH. Le rendement cible
(> +70 %) est atteint, la cible de drawdown (< 25 %) ne l'est pas.

**Changement de sémantique.** Les chiffres D-066 (+163,74 % à 7 j/25 pb, +238,13 % à
14 j/25 pb) provenaient du filtre historique « EMA200 **et** score > 0 ». Le mode
`none` est désormais le relatif pur demandé par le brief et ne les reproduit pas ; le
tableau ci-dessus est la nouvelle référence.

**Vérifié**
```
cd backend && .venv/bin/python -m pytest -q -o addopts=""   → 593 passed
bash scripts/check.sh                                       → TOUT EST VERT
```
593 tests = 587 + 6 nouveaux tests dual momentum. `TRADING_MODE=paper`, aucun ordre
réel, chemin live toujours fermé. Aucun filtre d'entrée ajouté aux stratégies
directionnelles ; le dual momentum reste un laboratoire de rotation, non branché sur
le runtime.

---

## 2026-11-05 · 07:30 — Frais maker : pas d'arête cachée ; rotation momentum mesurée (D-065, D-066)

**Fait — sensibilité aux frais maker.** `scripts/backtest.py` accepte `--maker-fees
[valeur]` (défaut 25), cumulable avec `--fee-bps` ; les trois balayages (`sweep`,
`swing`, `meanrev`) utilisent la même grille dédupliquée. C'est une **sensibilité au
coût**, pas un modèle d'exécution maker : le fill reste la clôture plus le slippage.

**Mesuré — swing D1, 60 mois, 36 scénarios.**
```
cd backend && .venv/bin/python scripts/backtest.py swing --months 60 \
  --symbols BTC/EUR,ETH/EUR,SOL/EUR --fee-bps 80 --maker-fees 25 \
  --swing-triggers both,donchian,value --exit-mode ema20,chandelier \
  --max-consecutive-losses 9999 --max-hwm-drawdown 1.0
```
→ 80 pb : 3 PF ≥ 1, 3 PF ≥ 1,30, PF max 2,31, net cumulé **−665,68 EUR**.
→ 25 pb : 8 PF ≥ 1, 3 PF ≥ 1,30, PF max 2,92, net cumulé encore **−64,98 EUR**.
Les seuls PF ≥ 1,30 restent des poches Donchian de 5 à 7 trades.

**Mesuré — mean reversion, 144 scénarios.**
→ 80 pb : 10 nets positifs, 3 PF ≥ 1,30, PF max 1,95, N médian 4.
→ 25 pb : 13 nets positifs, 7 PF ≥ 1,30, PF max 2,85, N médian 4 ; aucune poche
au-delà de 15 trades n'atteint PF 1,30. Scénario RSI 32/touch à 25 pb : SOL H4
6 trades PF 2,26 (+49,80 EUR), BTC H4 4 trades (−32,06), BTC D1 2 trades (−35,87),
ETH H4 4 trades (−32,83), ETH D1 1 trade (+53,12), SOL D1 0.
**Verdict** : les frais expliquent une partie des pertes, pas l'absence d'arête.
D-065.

**Fait — laboratoire de rotation.** `app/backtest/rotation.py` et
`scripts/lab_rotation.py` : univers BTC/ETH/SOL/CASH, score = moyenne des rendements
30 et 60 jours, 100 % sur le meilleur actif seulement s'il clôture au-dessus de son
EMA200 D1 et si le score est positif, sinon 100 % cash. Cadence 7 ou 14 jours, frais
et slippage par côté, mark-to-market quotidien. 6 tests unitaires.

**Mesuré — 2021-11 → 2026-11, 1 762 bougies D1 communes.**
```
cd backend && .venv/bin/python scripts/lab_rotation.py --months 60 \
  --fee-bps 25,80 --cadence-days 7,14 --verbose
```
| cadence | frais | équité finale | retour | DD max | rotations | frais |
|---|---:|---:|---:|---:|---:|---:|
| 7 j | 25 pb | 2 637,37 | +163,74 % | 54,57 % | 48 (9,9/an) | 391,12 |
| 14 j | 25 pb | 3 381,33 | +238,13 % | 60,13 % | 34 (7,0/an) | 443,16 |
| 7 j | 80 pb | 1 774,94 | +77,49 % | 58,80 % | 48 | 994,12 |
| 14 j | 80 pb | 2 512,46 | +151,25 % | 61,84 % | 34 | 1 200,24 |

Buy & hold même fenêtre : BTC +69,7 %, ETH −39,6 %, SOL −44,4 %. Petit compte
9,37 EUR → 24,71 EUR (mêmes proportions), mais les minimums d'ordre de l'exchange ne
sont pas modélisés par le laboratoire. **Verdict** : la rotation bat le buy & hold et
tient la cadence visée, mais des drawdowns de 55–62 % sont hors du critère de 20 %.
Laboratoire prometteur, **non activé**. D-066.

**Vérifié**
```
cd backend && .venv/bin/python -m pytest -q -o addopts=""   → 587 passed
bash scripts/check.sh                                       → TOUT EST VERT
```
587 tests = 581 + 6 rotation. `TRADING_MODE=paper`, aucun ordre réel, chemin live
toujours fermé. Aucun quatrième filtre d'entrée ajouté aux stratégies existantes.

---

## 2026-11-05 · 06:45 — Panic-sell réel, clé kill-switch dédiée, sonde 3.1 et mean reversion rejetée (D-063, D-064)

**Fait — plomberie d'urgence.**

- `app/execution/live.py` : `panic_sell()` annule **tous** les ordres ouverts, puis
  vend au marché chaque solde de base réellement détenu — y compris hors univers
  configuré. Chaque vente est vérifiée (résidu > 0,1 % = erreur), et `emergency_exit`
  ré-annule les ordres du symbole avant de vendre pour qu'un stop ne double pas la
  sortie. `PanicReport` expose les ventes, les annulations et les erreurs sans lever.
- `app/runtime/recovery.py` : `record_panic_exits()` écrit les **fills réels** au
  ledger (prix, frais, slippage), y compris pour un solde sans position en base
  (`EMERGENCY_EXIT` sans `position_id`), puis force `EMERGENCY_HALT`. Un échec partiel
  lève `PanicLiquidationError` **après** la halte.
- `app/api/main.py` : le `409` « panic réel non câblé » a disparu. Le mode `LIVE`
  passe par `panic_sell` + `record_panic_exits`, et une vente manquée répond `502`
  avec la liste de ce qui reste exposé.
- `app/core/settings.py` + `scripts/kill_switch.py` : paire secondaire optionnelle
  `KILL_SWITCH_API_KEY` / `KILL_SWITCH_SECRET`, utilisée en priorité par le
  kill-switch. Sans elle, repli averti sur la clé du bot (collision de nonce possible).
  Une paire incomplète refuse le démarrage.
- `scripts/live_probe.py` : sonde 3.1, ordre réel volontairement sous le minimum du
  marché, plafonné à 0,05 EUR, avec revente immédiate si l'ordre était accepté.

**Vérifié — sonde 3.1 sur Kraken.**
```
cd backend && .venv/bin/python scripts/live_probe.py --confirm-live --symbol BTC/EUR
→ mode paper (inchangé) · solde libre 9.37 EUR
→ ordre volontairement invalide : BUY market 7E-7 BTC/EUR (≈ 0,0500 EUR)
→ InvalidOrder: kraken {"error":["EGeneral:Invalid arguments:volume minimum not met"]}
→ ordres ouverts après le test : 0 · aucun ordre créé, aucun plantage
```
Le compte principal a servi de sonde : aucun sous-compte dédié n'existe encore. Aucun
ordre réel n'a été exécuté.

**Fait — laboratoire Mean Reversion Bollinger.** `app/backtest/mean_reversion.py` et
`backtest.py meanrev` implémentent l'hypothèse demandée : clôture sous la bande basse
(20 ; 2), RSI(14) < 32, volume > SMA(volume, 20), sortie au contact de la bande médiane
ou stop structurel sous le creux des 10 bougies. Le pare-feu reste l'autorité ; la
variante `raw` neutralise uniquement le filtre EMA200 via `allow_counter_trend`
(laboratoire, jamais lu depuis l'environnement) pour distinguer l'hypothèse de l'effet
du filtre de tendance.

**Mesuré — 2021-2026, BTC/ETH/SOL, H4 et D1, 144 scénarios.**
```
cd backend && .venv/bin/python scripts/backtest.py meanrev --months 60 \
  --symbols BTC/EUR,ETH/EUR,SOL/EUR --timeframes 4h,1d \
  --mr-rsi 30,32,35 --mr-exit touch,close --mr-variants gated,raw \
  --fee-bps 80,100
→ 144 scénarios · 18 nets positifs · 5 PF ≥ 1,30 (tous N = 2 à 6)
→ variante gated : PF max 1,95 (SOL H4, RSI 30, N = 2), net cumulé −1 730 EUR
→ variante raw   : PF max 0,85, net cumulé −4 804 EUR
```
Scénario principal demandé (RSI 32, `touch`, 80 pb) : BTC H4 4 trades PF 0,00
(−53,25 EUR), ETH H4 4 trades PF 0,00 (−54,00), SOL H4 6 trades PF 1,28 (+15,53),
BTC D1 2 trades PF 0,00 (−46,48), ETH D1 1 trade +47,31, SOL D1 0 trade.
**Hypothèse rejetée** : l'arête n'existe pas hors tendance haussière, et les rares
scénarios positifs tiennent sur un échantillon non interprétable.

**Vérifié — suite complète.**
```
cd backend && .venv/bin/python -m pytest -q -o addopts=""   → 581 passed
bash scripts/check.sh                                       → TOUT EST VERT
```
581 tests = 570 précédents + 7 plomberie d'urgence + 4 mean reversion. Le golden a été
rebéni après l'ajout de `allow_counter_trend` : seules `created_at` et
`risk_fingerprint` changent, les métriques sont identiques.

**Décidé** — Rien n'est activé : `TRADING_MODE=paper`, aucun ordre réel, chemin live
toujours fermé. Le seuil d'activation (PF ≥ 1,30 **et** N ≥ 100 sur 2021-2026) reste
gelé et non atteint. Pas de quatrième filtre : le prochain levier reste la cadence de
décision (H1) ou la couverture multi-paires. La seconde clé Kraken reste à créer côté
exchange ; le code est prêt.

---

## 2026-11-05 · 06:30 — LLM D1 mesuré : il filtre les perdants, mais coupe 70 % des gagnants (D-061)

**Fait** — Le blocage Ollama de l'entrée du 2026-11-04 19:30 est levé. L'installation
système reste cassée (`/usr/local/lib/ollama` vide), mais le paquet officiel 0.40.14 a
été installé **sans sudo** dans `~/.local/opt/ollama-0.40.14`, et un second serveur
écoute sur `127.0.0.1:11435` avec `OLLAMA_MODELS=/mnt/e/models/ollama`. Le GPU
RTX 5070 Ti est utilisé ; premier chargement à froid 88 s, appels suivants 0,2–0,3 s.
L'archive (1,5 Go) est dans `/tmp/opencode/ollama-dl/`.

**Mesuré — `eval_llm_swing.py`, tout l'historique, 80 pb/côté, sortie Chandelier**
144 trades, **144 appels non dégradés** (30 BUY, 114 HOLD) :

| paire | trades | gagnants | approuvés | rétention | filtration |
|---|---|---|---|---|---|
| BTC/EUR | 71 | 14 | 16 | 42,9 % | 82,5 % |
| ETH/EUR | 62 | 8 | 12 | 12,5 % | 79,6 % |
| SOL/EUR | 11 | 1 | 2 | 0,0 % | 80,0 % |
| **global** | **144** | **23** | **30** | **30,4 %** | **81,0 %** |

Le modèle **filtre 81 % des perdants** (98/121), au-delà des 25 % demandés, mais il
**rejette 69,6 % des gagnants** (16/23) : rétention 30,4 %, verdict
`KO rétention<90%`. Il est trop sélectif. La confiance ne discrimine pas : 0,65 en
moyenne chez les gagnants, 0,62 chez les perdants ; le seuil de confiance n'est pas le
levier.

**Vérifié**
```
cd backend && LLM_BASE_URL=http://127.0.0.1:11435/v1 .venv/bin/python \
  scripts/eval_llm_swing.py --symbols BTC/EUR,ETH/EUR,SOL/EUR --months 0 \
  --fee-bps 80 --triggers both --exit-mode chandelier --out /tmp/eval_llm_swing.json
→ 144 trades, 144/144 non dégradés, rétention 30,4 %, filtration 81,0 %
```
Aucun ordre passé, aucune écriture en base.

**Décidé** — Le critère LLM D1 n'est **pas** satisfait. Le mode swing reste **non
activé**, `SWING_EXIT_MODE=ema20` par défaut, le chemin live reste fermé, aucun
changement de `.env`, aucun commit. Le prochain levier est le prompt D1 ou la définition
du signal d'entrée, pas le seuil de confiance ni un quatrième filtre.

---

## 2026-11-04 · 19:45 — Dashboard : jauges de risque, activité et refus du pare-feu (D-062)

**Fait** — Le dashboard devient un poste de supervision complet, toujours en client
mince Node.js sans dépendance.

- **API** : `friendly_settings` expose en lecture seule les plafonds hebdomadaire,
  depuis le plus haut, de pertes consécutives et le risque par achat du preset.
- **Proxy** : `GET /api/history/{table}` côté Node, limité à `llm_signals`,
  `risk_evaluations`, `orders` et `positions`, avec `limit` borné à 1..50 (défaut 20).
  Une table inconnue est refusée en `400` avant l'appel FastAPI.
- **Écran** : cinq jauges de risque, courbe du capital avec périodes 24 h / 7 j / 30 j /
  tout, infobulle et résumé haut/bas, histogramme quotidien avec infobulle, refus du
  pare-feu libellés en français, onglets Signaux / Pare-feu / Ordres / Positions,
  badge `PAPER`/`LIVE`, indicateur de fraîcheur, bouton « Recharger » des réglages,
  lien d'évitement, focus visible, onglets clavier, `aria-live`, favicon local.
- **Documentation** : `docs/DASHBOARD.md` (architecture, panneaux, contrat API,
  sécurité, dépannage, limites), liens depuis `README.md` et `dashboard/README.md`,
  mise à jour d'`ARCHITECTURE.md` et de la feuille de route 1.12.

**Vérifié**
```
cd dashboard && node --test test/          → 26 tests, 26 pass
cd backend && .venv/bin/python -m pytest   → 570 passed (1 warning Starlette)
bash scripts/check.sh                      → TOUT EST VERT
```

Le `check.sh` couvre l'outillage, les secrets, les 570 tests Python, les 9 migrations,
les drawdowns, la documentation, l'index du code, la syntaxe de `server.js`, les 26
tests Node et le golden de backtest.

Un smoke test Chromium headless a été exécuté sur une fausse API et une copie temporaire
du dashboard (aucun `.env`, aucun ordre réel) : mode `PAPER`, connexion SSE, 9 cartes,
jauges, quatre périodes de courbe, infobulle, histogramme, 4 onglets, changement de
limite, rechargement des réglages, aucune erreur JavaScript. La capture est dans
`/tmp/opencode/dashboard.png` (hors dépôt).

**Décidé** — D-062 : historique en liste blanche, volumes bornés, plafonds de risque
permanents en lecture seule dans le dashboard, TOTP frais réservé au panic-sell.

**Limites** — Pas de test navigateur automatisé dans `check.sh` (smoke test manuel) ;
pas encore de TOTP frais pour les réglages ; aucun commit, aucun ordre réel, aucun
changement de `.env` ou `.env.local`.

---

## 2026-11-04 · 19:30 — Quatre chantiers swing : Chandelier mesuré, LLM D1 bloqué par Ollama (D-061)

**Fait** — Les quatre chantiers du brief sont implémentés et testés.

1. **LLM D1** : prompt `D1_SYSTEM_PROMPT` / `v3-d1` séparé du H4 (intact), payload
   d'indicateurs D1 sans fuite H4, `decision_timeframe` propagé. `eval_llm_swing.py`
   rejoue les trades sans passer d'ordre et calcule rétention/filtration.
2. **Sortie Chandelier** : `max(High_20) − 3,0 × ATR_14`, cliquet haussier, sortie à la
   clôture sous le niveau. `SWING_EXIT_MODE=ema20` par défaut, `chandelier` en option ;
   période et multiple paramétrables.
3. **Infra D1** : migration `0009_allow_1d_timeframe.sql` **appliquée** sur Supabase
   (`1h`, `4h`, `1d` ; couverture 86 400 s ; vue `security_invoker`). Scheduler à
   **00:05 UTC** pour le D1 (délai de 300 s après clôture).
4. **Breakeven live** : `update_stop_loss_order()` édite si `editOrder` existe, sinon
   crée le nouveau stop **avant** d'annuler l'ancien, vérifie le prix, et retire le
   nouveau si l'ancien ne peut pas être annulé. Non branché en production.

**Mesuré — Chandelier vs EMA20, 80 pb/côté, coupe-circuits levés**
2021-11 → 2026-11 : BTC 0,44 → **0,77** (−12,69 % → −4,81 %, 23 trades) ; ETH 0,57 →
0,38 ; SOL 0,19 → 0,14. **Aucun positif.**
Tout l'historique : BTC 87 trades PF 2,20 → **71 trades PF 2,81** (+192,47 %, DD
11,99 %) ; ETH 74 trades PF 1,10 → **62 trades PF 1,93** (+68,29 %) ; SOL 13 → 11
trades, PF 0,19 → 0,14. BTC et ETH passent PF/payoff/MDD/N, SOL non.

**Blocage — la mesure LLM ne vaut rien.** 144 appels sur les trades Chandelier :
**144/144 repli dégradé HOLD**, 0 approbation, rétention 0 %, filtration 100 %. Ollama
0.40.14 répond HTTP 500 `error starting llama-server: llama-server binary not found`.
Ce n'est pas un verdict du modèle. Aucune réparation système tentée ; rejouer après
réparation avant toute conclusion. **Levée le 2026-11-05** : voir l'entrée du 06:30 —
144 appels non dégradés, rétention 30,4 %, filtration 81,0 %, critère de rétention
non satisfait.

**Vérifié** — `pytest -q -o addopts=""` → **570 passed** (1 warning Starlette) ;
`db_migrate.py status` → 9 migrations appliquées, 0 en attente ; golden re-béni après
`replay` montrant des métriques identiques (seuls `created_at` et `risk_fingerprint`
changent). Aucun ordre réel, aucun changement de `.env`, aucun commit.

**Décidé** — D-061. Critères swing révisés : PF ≥ 1,35 net, payoff ≥ 3,5, MDD ≤ 20 %,
N ≥ 50 sur l'historique complet ; abandon du winrate ≥ 40 %. Le mode reste **non
activé**, le live reste fermé.

---

## 2026-11-04 · 18:30 — Moteur swing Daily : la mécanique est prête, l'arête ne l'est pas (D-060)

**Fait** — Un mode `SWING_MACRO_D1` complet, du filtre d'entrée au backtest multi-années.

1. **Entrée D1** : clôture au-dessus de l'EMA50 **et** de l'EMA200, pente EMA50 positive
   sur 5 jours, puis cassure Donchian 20 **ou** rebond de valeur EMA20 avec RSI 50–65.
   `DECISION_TIMEFRAME=1d` est exigé au démarrage.
2. **Risque** : `StopMode.STRUCTURAL_D1` sous le creux des 10 D1, plafonné à 5 % sous
   l'entrée ; breakeven à +1 R (papier) ; sorties EMA20 D1 ou Bollinger (20 ; 2,5) avec
   divergence baissière. Pas de take-profit fixe.
3. **Petit compte** : 100 % d'exposition sous 50 EUR via
   `SMALL_ACCOUNT_FULL_ALLOCATION`, avec un plancher de viabilité qui porte le risque au
   minimum nécessaire pour atteindre le notionnel Kraken (~10 EUR), plafonné à 5 %.
4. **Mesure** : `backtest.py swing` agrège le D1 depuis le H4 en base (journée incomplète
   ignorée, jamais interpolée) et réutilise `evaluate()` + `PaperBroker`.

**Mesuré — 2021-11 → 2026-11, 80 pb/côté, coupe-circuits levés**
BTC `both` : 31 trades (7,2/an), réussite 9,7 %, payoff 4,06, PF 0,44, −126,94 EUR.
ETH `both` : 19 trades, PF 0,57, −55,45 EUR. SOL `both` : 13 trades, PF 0,19, −55,46 EUR.
**Aucun scénario positif sur la fenêtre demandée.** Les 5 trades Donchian d'ETH sont
positifs (PF 2,11) mais l'échantillon est trop petit pour conclure.

**Mesuré — tout l'historique**
BTC `both` : 87 trades (7,1/an), réussite 17,2 %, payoff 10,56, PF 2,20, +148,9 %.
BTC Donchian seul : 37 trades (3,0/an), réussite 35,1 %, PF 4,23, +199,9 %.
ETH `value` : 54 trades (5,2/an), PF 1,67, +36,5 %. La réussite de 40 % n'est jamais
atteinte : c'est un trend-following à faible taux de réussite et fort payoff, pas un
système à 40 % de trades gagnants. Durée moyenne 9,4 j (BTC) / 5,8 j (ETH), dans la
cible 3–15 j. Sorties BTC : 39 stops, 46 EMA20, 2 Bollinger.

**Constat** : le résultat positif vient des cycles 2014–2021. Sur les cinq dernières
années, le mode perd sur les trois paires. Le levier n'est donc pas la cadence D1 seule :
il faut un filtre de régime ou une sortie moins whipsaw que l'EMA20, pas un quatrième
filtre d'entrée.

**Décidé** — D-060. Le mode est implémenté et testé mais **non activé** ; aucun ordre
réel, aucun changement de `.env`.

**Vérifié par** — `pytest -o addopts=""` → **520 passed** ; `backtest.py swing
--symbols BTC/EUR,ETH/EUR,SOL/EUR --months 60 --fee-bps 80 --max-consecutive-losses 9999
--max-hwm-drawdown 1.0` → 9 lignes, aucune OK ; même commande `--months 0` → BTC
Donchian PF 4,23, BTC both PF 2,20, ETH value PF 1,67 ; `replay --bless` → métriques
identiques (seul le fingerprint de risque change, nouveaux champs aux valeurs par
défaut).

**Reste** — mesurer un filtre de régime (BTC vs ETH, breadth) ou une sortie moins
whipsaw ; ne pas figer les seuils sur 31 ou 87 trades ; ne pas activer le réel.

---

## 2026-11-04 · 16:15 — Le repli H1 ne débloque pas N, et le verrou faussait la mesure (D-057 → D-059)

**Fait** — L'hygiène de build, un second mode d'entrée, et la réparation du banc.

1. **Hygiène** : compteur de tests à jour (477 → 497), D-057 (plancher de 100 Mo libres
   sur Supabase) écrite et référencée dans `AGENTS.md` §7, index du code régénéré,
   `check.sh` **vert**.
2. **Second mode d'entrée** (D-058) : `EntryMode` (`EMA50_H4` | `PULLBACK_H1`) choisi
   par `ENTRY_MODE`, défaut inchangé. Le mode H1 exige que le bas de la dernière H1
   touche l'EMA50 H1, que la clôture referme au-dessus, une extension ≤ 1 ATR H1 et un
   RSI H1 ≤ 55. Mêmes garde-fous, même sizing, même pare-feu. `sweep --entry-modes`
   compare les deux modes sur les mêmes bougies.
3. **Banc réparé** (D-059) : `sweep` expose désormais `gel` (rejets par coupe-circuit
   *permanent*) et la date du dernier trade, et sait lever les deux plafonds
   (`--max-consecutive-losses`, `--max-hwm-drawdown`). Sans cela, la fenêtre de 24 mois
   s'arrêtait au premier mauvais mois.

**Mesuré — la bande RSI du brief est vide par construction.** Sur 102 replis BTC, le
RSI(14) H1 d'une bougie qui referme au-dessus de son EMA50 vaut 45 à 60 : **aucune**
occurrence sous 45. La bande 38–45 ne filtre pas, elle supprime. Corrigée en 38–55
(plafond anti-extension) ; la zone de valeur est portée par le contact EMA50.

**Mesuré — 48 scénarios, 24 mois, coupe-circuits levés** (3 paires × 2 modes ×
4 pentes × 2 niveaux de frais) : **aucun positif**. PF de 0,11 à 0,62 ; N de 14 à 39
trades par paire et par 24 mois. Meilleur PF : ETH `EMA50_H4` pente 2,0 → 0,62 sur
18 trades (−79,78 EUR). Le repli H1 améliore BTC à pente égale (PF 0,46 contre 0,29 à
1,5 ; DD 13,2 % contre 21,9 %) mais fait moins bien sur ETH (0,50 contre 0,62) et SOL
(0,34 contre 0,45) : **déplacer le point d'entrée ne change pas le signe**.

**Mesuré — le verrou expliquait une partie des anciens chiffres.** BTC `EMA50_H4`
pente 2,0 : **9 trades** avec `max_consecutive_losses=4` (dernier le 2025-08-02) contre
**21** levé (dernier le 2026-10-15). Les « 2 à 9 trades par paire et par an » de la
session précédente étaient moitié rareté du setup, moitié gel de la mesure.

**Constat** : le seuil de N ≥ 100 n'est pas atteignable par paire à cadence H4. En
cumulant les trois paires à pente 0 (mesures indépendantes, chacune repartant de
1 000 EUR), on totalise **95 trades** (H4) et **87** (H1) sur 24 mois. Le plafond est
la cadence de décision (une opportunité H1 sur quatre est seulement vue), pas la
finesse du filtre.

**Décidé** — D-057 (plancher de stockage), D-058 (deux modes d'entrée, RSI corrigé),
D-059 (balayage avec coupe-circuits levés et gel visible).

**Vérifié par** — `pytest -o addopts=""` → **497 passed** ; `check.sh` → **TOUT EST
VERT** ; `backtest.py sweep --months 24 --entry-modes EMA50_H4,PULLBACK_H1
--max-consecutive-losses 9999 --max-hwm-drawdown 1.0` → 48 lignes, aucune OK ;
`backtest.py replay` → métriques identiques, fingerprint re-bénit (les nouveaux
réglages ne changent aucun comportement par défaut).

**Reste** — mesurer une cadence H1 ou un portefeuille multi-paires ; ne pas empiler un
troisième filtre d'entrée. Le chemin live reste fermé, aucun ordre réel.

---

## 2026-11-04 · 17:20 — 13 ans d'historique, 24 scénarios, zéro rentable (D-053 → D-056)

**Fait** — Les trois chantiers prioritaires du brief, et le quatrième gelé.

1. **Ingestion multi-années (jalon 1)** : `app/market/kraken_archive.py` lit les
   archives OHLCVT de Kraken **par requêtes HTTP Range** (répertoire central + membres,
   ZIP64 géré), `app/market/history.py` analyse le CSV, détecte les trous, agrège
   H1 → H4 et écrit par lots idempotents, `scripts/ingest_history.py` pilote le tout.
   Migration 0008 : `market_candles_history` + `v_history_coverage`, RLS et
   révocation. Aucune hypertable : TimescaleDB n'existe pas sur Supabase 17 et
   158 000 lignes ne justifient pas de partition.
2. **Balayage statistique (jalon 2)** : `backtest.py sweep` — 24 mois, 3 paires,
   pentes 0/1,0/1,5/2,0 ATR, frais 80 et 100 pb, équité virtuelle 1 000 EUR.
   Métriques PF, espérance, drawdown, N, avec verdict par les seuils du brief.
3. **Capital découplé (jalon 3)** : `PAPER_START_EQUITY` passe de 9,37 à **1 000 EUR**
   (existant depuis la phase 1, aucune ligne de code nouvelle) — la formule de sizing
   est enfin éprouvable sans toucher au compte.
4. **Ordres Maker (chantier 4)** : **rien écrit**, gel décidé en 2.10. Optimiser
   l'exécution d'une stratégie qui perd avant frais ne fait que perdre plus lentement.

**Mesuré — historique** (`ingest_history.py --source full`) : BTC/EUR 113 899 H1
depuis 2013-09-10, ETH/EUR 97 407 depuis 2015-08-07, SOL/EUR 47 041 depuis
2021-06-17. Cohérence H1 → H4 : **aucune bougie divergente** sur les trois paires.
Manquantes : 1,18 % BTC, 1,18 % ETH, 0,30 % SOL (concentrées en 2013-2014), plus un
trou de 111 h en H1 entre le 01 et le 05/10/2026 (soudure archive ↔ REST), signalé et
non interpolé.

**Mesuré — balayage 24 mois** (2024-11-04 → 2026-11-04, 4 378 H4 par paire) :

| paire | meilleur scénario | trades | PF | espérance | net | B&H |
|---|---|---|---|---|---|---|
| BTC/EUR | pente 0, 80 pb | 6 | 0,29 | −10,83 | −64,96 | +11,67 % |
| ETH/EUR | pente 2,0, 80 pb | 18 | 0,62 | −4,43 | −79,78 | −7,48 % |
| SOL/EUR | pente 0, 80 pb | 15 | 0,62 | −4,67 | −70,12 | −43,37 % |

**24 scénarios, zéro positif.** PF de 0,00 à 0,62 ; à 100 pb/côté chacun perd 8 à
25 EUR de plus. Aucun n'atteint N ≥ 100 : la règle d'entrée produit 2 à 9 trades par
paire et par an. **Le problème n'est pas la profondeur d'historique, c'est la rareté
du setup.** Le filtre de pente protège relativement sur SOL (B&H −43 % contre −12 %)
mais ne crée d'arête nulle part.

**Décidé** — D-053 (Range plutôt que téléchargement), D-054 (table simple, pas
d'hypertable), D-055 (trous signalés, jamais interpolés), D-056 (balayage avec un
`propose` constant plutôt que `mechanical=True`, qui laisse `trades` vide).

**Vérifié par** — `db_migrate.py apply` → 0008 appliquée ; `ingest_history.py
--source full` → 3 paires, cohérence OK ; `ingest_history.py --report` → tableau
ci-dessus ; `backtest.py sweep --months 24` → 24 lignes, aucune OK ; `pytest
-o addopts=""` → **477 passed** ; `check.sh` → **TOUT EST VERT**.

**Reste** — élargir la règle d'entrée pour obtenir un N interprétable et refaire le
balayage ; ne rien figer sur ces chiffres. Le chemin live reste fermé.

---

## 2026-11-04 · 16:45 — Mandat short : +0,93 % sur un seul trade, pas une preuve (D-052)

**Fait** — `app/backtest/short_lab.py` + `scripts/short_lab.py` : mesure du mandat
short hors production, mêmes bougies, mêmes frais (0,80 %/côté), même slippage. Aucun
ordre, aucune écriture. La règle miroir vend un rallye dans une structure baissière
(prix sous EMA200, EMA50 sous EMA200, pente ≤ 0, RSI 30–65).

**Mesuré** — BTC, fenêtre du golden : 1 trade le 29 octobre, **+0,0871 EUR (+0,93 %)**
avec stop 2,5/TP 1,5 ; **+0,1858 EUR (+1,98 %)** avec stop 3/TP 2 ; la variante
« distance −2..0 ATR » perd −2,91 % sur 2 trades. Buy & hold BTC : −6,03 %.

**Limite dure** — Kraken spot ne permet pas le short. Kraken Futures a un environnement
demo, mais c'est un autre adaptateur (contrats, USD, levier, liquidation, financement) ;
9,37 EUR est trop petit pour ce produit. `SHORT` n'est pas câblé dans le schéma, le
Risk Gateway, le broker papier ni l'orchestrateur. **Un trade ne prouve rien** : le
laboratoire dit seulement que le mandat mérite une mesure multi-régimes, pas qu'il est
rentable.

**Vérifié par** — `short_lab.py` (deux exécutions, sorties ci-dessus) ; `pytest` →
442 tests ; `check.sh` → **TOUT EST VERT**.

---

## 2026-11-04 · 16:35 — Filtre de pente EMA200 : moins de pertes, pas d'arête (D-051)

**Fait** — `MarketSnapshot.ema_200_slope_atr` (pente EMA200 H4 sur 60 bougies, en ATR)
est calculée sans lookahead dans `build_snapshot` ; `RiskConfig.entry_ema200_slope_min`
vaut 2,0 ATR dans les presets et `entry_rule` refuse une pente insuffisante. Le golden a
été ré-enregistré après revue : 44 → 19 décisions dans la zone, 3 → 2 trades,
−0,4811 → −0,3268 EUR.

**Mesuré** — seuils de pente : 0 ATR = 3 trades −5,13 % ; 1–2 ATR = 2 trades −3,49 % ;
3–5 ATR = 1 trade −1,48 %. **Aucun seuil ne produit un PnL positif avec des trades.**
Mesure 7 paires avec le filtre : 2 trades cumulés (BTC), −0,3268 EUR ; les alts ne
produisent plus aucun trade. Le filtre réduit la perte de 32 % mais ne crée pas d'arête.

**Vérifié par** — `pytest` → 442 tests ; `replay --bless` → golden cohérent ; `check.sh`
→ **TOUT EST VERT**.

---

## 2026-11-04 · 16:20 — Le seuil 0,90 supprime les trades, il ne crée pas d'arête

**Mesuré** — `scenario --min-confidence` sur le golden BTC : 0,60 à 0,82 laissent 3
trades et −5,09 à −5,13 % ; 0,85 laisse 3 trades et −5,15 % ; **0,90 ne laisse aucun
trade (0,00 %)**. Un PnL nul sans trade n'est pas une stratégie positive, c'est l'arrêt.
Le filtre H1 positif reste le moins mauvais avec 2 trades et −3,44 %.

**Conséquence** — le point « stratégie positive » n'est pas résolu. Le chemin live est
prêt, mais l'activer maintenant reviendrait à payer des frais pour une entrée sans
arête. Prochain levier : le signal d'entrée, pas le seuil ni la sortie.

---

## 2026-11-04 · 16:10 — Chemin live écrit et testé hors réseau (D-050)

**Fait** — `app/execution/live.py` : achat marché avec stop bracket, attente du fill,
lecture des frais réels, vérification du stop chez Kraken, revente immédiate si le stop
manque, sortie qui annule les protections avant de vendre et réarme le stop si la vente
échoue. `factory.py` choisit papier/live et refuse testnet. `main.py` démarre en live
seulement si la réconciliation est propre. `scripts/reconcile.py --apply --confirm`
liquide les positions non protégées ; `kill_switch.py --confirm-live` et l'API panic
utilisent le broker réel. En live, la boucle lit d'abord le solde et le stop distants :
position plate → elle enregistre la vente réelle sans renvoyer d'ordre ; solde supérieur
à la position → halte ; stop absent → vente d'urgence puis halte.

**Sécurité** — pas de TP exchange tant que l'OCO n'est pas écrit (un TP séparé peut
vendre deux fois) ; le TP reste local. Le broker refuse d'entrer si un solde de base
existe déjà sur la paire : **sous-compte dédié obligatoire**.

**Pas fait** — aucun ordre réel n'a été envoyé. Il reste à créer le sous-compte, choisir
le montant, poser les trois verrous et faire le canary de la phase 3.

**Vérifié par** — `pytest` → 440 tests ; `node --test` → 22 tests ; `node --check` OK ;
`check.sh` → **TOUT EST VERT**.

---

## 2026-11-04 · 15:35 — Choix : assumer la perte nette au stop, sans réduire la taille (D-049)

**Décidé** — après la correction des frais, le risque affiché reste **brut** : la perte
nette au stop inclut les 1,60 % d'aller-retour, soit ~1,4× le budget de 1,75 %. On ne
réduit pas la taille, car plusieurs tickets passeraient sous le minimum Kraken. Le
dashboard affiche désormais « Risque brut » et « Perte au stop (frais inclus) » ;
`/api/status` expose `estimated_net_risk_quote` et `fee_rate`. Les coupe-circuits
restent calculés sur le PnL net.

**Pas fait** — les ordres limit (0,40 %/côté au lieu de 0,80 %) attendent : le backtest
ne modélise pas les fills limit, et l'entrée est déjà négative avant frais. Optimiser
l'exécution ne corrige pas une entrée perdante.

**Vérifié par** — `pytest tests/test_api.py` → 19 tests ; `node --test` → 22 tests ;
`pytest --collect-only` → 422 tests ; `node --check public/app.js` OK. Un `check.sh`
complet suit.

---

## 2026-11-04 · 15:20 — Frais Kraken réels : 0,80 %/côté, pas 0,26 % (D-048)

**Constat** — `fetch_trading_fee("BTC/EUR")` sur le compte renvoie `taker=0.008`,
`maker=0.004`, volume 30 jours 0, prochain palier à 2 500 USD. CCXT exposait
`0.0026/0.0016` : un tarif historique. La grille Kraken du 2026-07-09 confirme le
palier 1 à **0,80 % taker / 0,40 % maker**. Le code utilisait `market['taker']`, donc
**sous-estimait les frais d'un facteur 3**.

**Corrigé** — `resolve_taker_fee()` lit le tarif du compte via `fetch_trading_fee`,
avec repli 0,008 ; `TAKER_FEE_PCT`/`MAKER_FEE_PCT` surchargeables ; `fee_buffer_pct`
Kraken passe à 0,016 (aller-retour 1,60 %). Paper, backtest, shadow, kill-switch et
API utilisent le tarif résolu.

**Mesuré après correction**
```
record BTC 150 bougies   44 décisions (22 BUY) · 3 trades · 0 gagnant
                         −0.4811 EUR (−5.13 %)   [avant : −0.3357]
measure 7 paires         4 trades · 0 gagnant · −0.6951 EUR   [avant : −0.4999]
scénario 3,0 ATR         −0.3603 EUR (−3.85 %)
scénario filtre H1       −0.3226 EUR (−3.44 %) · aucun scénario positif
A/B leçons               −3.49 % sans · −3.45 % avec · non concluant
```

**Conséquence** — à 9,37 EUR, un aller-retour à 1,60 % coûte ~0,064 EUR sur un ticket
de 4 EUR, soit ~39 % du budget de risque (0,164 EUR). Le prochain levier n'est pas la
sortie, c'est l'entrée et le coût des frais. Ne pas passer en réel sans une mesure
positive **nette de frais**.

---

## 2026-11-04 · 15:05 — Premier A/B de la mémoire : non concluant

**Mesuré** — BTC/EUR, 30 bougies H4, prompt avec et sans deux leçons génériques
(recalculé après correction des frais, voir 15:20) :
```
sans leçons   19 décisions · 11 BUY · 2 trades · −0.3268 EUR (−3.49 %)
avec leçons   21 décisions · 14 BUY · 2 trades · −0.3229 EUR (−3.45 %)
```
**Constat** — l'écart (+0,0039 EUR) est dans le bruit ; les deux scénarios perdent,
0 gagnant. Les leçons n'ont pas empêché les achats perdants. Avec 2 trades, on ne
peut pas conclure sur l'utilité de la mémoire — seulement dire que le mécanisme
fonctionne.

**Décision** — ne pas présenter la mémoire comme un gain. Attendre au moins 5
résultats réels, lancer `lessons.py review`, puis refaire l'A/B sur la fenêtre
complète. Le golden reste la référence du prompt de base ; les leçons sont mesurées
par `measure --lessons-file`.

---

## 2026-11-04 · 14:55 — Mémoire de leçons : une relecture, pas un entraînement (D-047)

**Construit**
- migration 0007 `lessons` : une seule version active par mode, expiration 30 jours,
  source des résultats et empreinte du journal.
- `app/llm/lessons.py` : digest des trades clos + shadow trades, validation des
  leçons (1 à 5, 240 caractères max, rejet d'une consigne de contournement), refus
  sous 5 résultats. `SignalClient.review` : un appel séparé, schéma JSON dédié.
- `scripts/lessons.py` : `review` (un appel, `--dry-run`, `--force`, `--show-digest`),
  `show`, `history`, `clear`.
- Injection : `SignalClient.propose(..., lessons=…)`, bloc « Leçons de tes dernières
  décisions » dans le prompt, `lessons_count` et `lessons_sha256` dans le payload
  persisté. Orchestrateur : lecture des leçons actives à chaque cycle.
- Dashboard : panneau « Leçons » ; API `/api/stats` expose la version active.
- A/B : `scripts/backtest.py measure --lessons-file`.

**Vérifié**
```
db_migrate.py apply       → 0007 appliquée (67 ms)
db_migrate.py verify      → 29 relations, 5 vues, 16 partitions
lessons.py review         → 5 shadow trades de test, 5 leçons, version 1
lessons.py show/history   → leçons actives puis purge
pytest --collect-only     → 415 tests
node --test               → 22 tests
```

**Constat** — le premier digest disait « Shadow trades évalués » sans préciser que
ces trades n'avaient pas été pris. Le modèle a écrit des leçons inversées (« les
rejets entraînent des pertes »). Correction : « achats NON pris · PnL contrefactuel ·
un négatif = perte évitée ». La deuxième relecture produit des leçons correctes
(« le rejet CONFIDENCE_TOO_LOW protège le capital »). Le libellé du digest est donc
partie intégrante de la qualité de l'apprentissage.

**Reste** — attendre 5 résultats réels, lancer `lessons.py review`, puis comparer
`measure` avec et sans leçons. Ne pas garder la mémoire si la mesure ne montre pas
un mieux.

---

## 2026-11-04 · 14:40 — Shadow trades : les achats non pris sont mesurés (D-046)

**Construit**
- migration 0006 `shadow_trades` (partitionnée ; `GATE_REJECTED_BUY` / `MODEL_HOLD`,
  plan `OPEN`/`NO_PLAN`, issues `STOP_LOSS`/`TAKE_PROFIT`/`END_OF_DATA`).
- `Orchestrator._record_shadow` : à chaque BUY refusé par le pare-feu et à chaque
  HOLD sur setup d'entrée, le plan est recalculé avec `evaluate(confidence=1.0,
  régime du signal)`. Aucun ordre, aucune position, aucun argent.
- `app/runtime/shadow.py` : `simulate_shadow` (stop prioritaire, frais et slippage
  du broker papier, fin de données) et `evaluate_open_shadow_trades`.
- `scripts/shadow_report.py` : résumé par kind et par code de rejet, `--evaluate`
  pour fermer les lignes `OPEN`.
- API `GET /api/stats` et panneau dashboard « Achats refusés ». D-046.

**Vérifié**
```
db_migrate.py apply       → 0006 appliquée (104 ms)
db_migrate.py verify      → 28 relations, 5 vues, 16 partitions
shadow_report.py          → 0 ligne (table vide au départ)
insert / close / summary  → 1 ligne OPEN puis STOP_LOSS −0.27, nettoyée
pytest --collect-only     → 403 tests
node --test               → 22 tests
```

**Constat** — la table est vide pour l'instant : les 7 derniers signaux sont des HOLD
antérieurs à la fonctionnalité. Elle se remplira aux prochains HOLD ou BUY refusés ;
`--evaluate` donnera alors le contrefactuel. Les lignes `NO_PLAN` diront si le refus
vient du minimum exchange ou de la structure, pas du modèle.

**Reste** — accumuler quelques semaines de lignes, lire `shadow_report.py`, puis
décider si le plancher de confiance ou la règle d'entrée doivent bouger.

---

## 2026-11-04 · 14:30 — Scénarios de sortie : le stop n'est pas le levier

**Construit**
- `scripts/backtest.py scenario` : rejoue le golden avec `--stop-atr`,
  `--take-profit-r`, `--min-confidence` et `--require-positive-h1`, sans écrire et
  sans appeler le LLM. `ReplayLLM` accepte un HOLD de scénario pour les décisions
  absentes, avec un compteur affiché.
- `RiskConfig.entry_require_positive_h1` (défaut `False`) : laboratoire pour exiger
  que la dernière H1 clôturée soit positive. **Pas activé en production.**

**Mesuré** (golden 44 décisions, BTC/EUR, décisions figées)
```
stop 2.5 / TP 2.0    3 trades  −0.3357 EUR  (−3.58 %)  référence
stop 3.0 / TP 2.0    2 trades  −0.2619 EUR  (−2.80 %)  3 décisions manquantes
stop 3.5 / TP 2.0    2 trades  −0.2957 EUR  (−3.16 %)  3 décisions manquantes
stop 2.5 / TP 3.0    3 trades  −0.3357 EUR  (−3.58 %)  TP jamais atteint
stop 3.5 / TP 3.0    2 trades  −0.2957 EUR  (−3.16 %)  TP jamais atteint
stop 4.0 / TP 3.0    2 trades  −0.2842 EUR  (−3.03 %)  13 décisions manquantes
2.5 + filtre H1 +    2 trades  −0.2238 EUR  (−2.39 %)  0 décision manquante
```

**Constat** — aucun scénario ne rend la stratégie positive. Les quatre trades de
référence sortent tous au stop ; le take-profit 2R/3R n'est jamais touché. Le 3,0 ATR
perd moins parce qu'un troisième achat devient impossible (notionnel sous le minimum
Kraken) : effet de sélection, pas un edge. Le filtre H1 positive évite un perdant et
donne −2,39 %, mais sur deux trades seulement. Trois trades ne distinguent pas un
edge d'un hasard.

**Décision** — ne pas changer le stop ou le TP en production. Accumuler des
échantillons (boucle papier, `shadow_trades`) et mesurer une fenêtre plus longue ou
un autre régime avant de figer un filtre. Le laboratoire `scenario` reste disponible.

**Vérifié**
```
pytest --collect-only          → 397 tests
pytest tests/test_backtest_golden.py → 3 verts (fingerprint re-béni, métriques identiques)
scenario 2.5/2.0               → identique au golden (−0.3357)
```

---

## 2026-11-04 · 14:20 — Dashboard pilotable, réglages en base, session 7 jours (D-044, D-045)

**Construit**
- `runtime_settings` (migration 0005) : une ligne par mode, payload JSONB, `updated_at`,
  `updated_by`. Le bot relit la ligne à chaque cycle (`Orchestrator._refresh_settings`) ;
  `.env` reste le point de départ, la base devient la vérité des réglages modifiés.
- `app/api/settings_store.py` : libellés français (Prudent / Équilibré / Audacieux /
  Micro), validation, fusion du payload, liste blanche `RUNTIME_ALLOWED_KEYS`.
- API : `GET /api/settings`, `POST /api/settings`, `GET /api/stats`.
- Dashboard : cartes de résultat, courbe du capital, gain/perte par jour, panneau
  modèle (dernière décision, conviction, latence, répartition, replis), formulaire de
  réglages sans jargon, bandeau d'arrêt avec compte à rebours et bouton « Reprendre
  maintenant ».
- `HALT` du modèle : solde puis `EMERGENCY_HALT` avec `auto_resume_at = now + 24 h` ;
  reprise auto au cycle suivant ou bouton. Un panic-sell humain n'a pas d'échéance.
- Prompt v3 : section « scénario d'achat » (pullback EMA50) et payload enrichi ; le
  modèle est passé de 0 BUY à 23 BUY sur BTC.
- Session : JWT 7 jours (`TOKEN_TTL_SECONDS = 604800`), cookie `tn_session` HttpOnly
  aligné sur le plus court des deux TTL. D-045.

**Vérifié** (commandes réelles)
```
pytest --collect-only          → 397 tests
node --test                    → 22 tests
db_migrate.py status            → 0005 appliquée à 12:49:49
db_migrate.py verify            → 26 relations, 5 vues, 16 partitions
API réelle + base réelle        → GET 200 (0.50), POST 200 (0.35/48 h), base 0.35/48,
                                  orchestrateur applique 0.35/48, combinaison invalide 422,
                                  payload restauré à {}
backtest.py record              → 44 décisions (23 BUY, 21 HOLD), 3 trades approuvés,
                                  3 perdants, −3,58 % vs B&H −6,03 %, golden 44
```

**Constat** — la calibration du prompt débloque l'achat : 36 BUY sur les sept paires,
4 trades approuvés, **0 gagnant**, −0,4999 EUR (−5,3 % du compte). BTC −3,58 % vs
buy & hold −6,03 % ; BNB −1,75 % vs −6,98 % ; ADA a produit 7 BUY mais tous refusés
par `SIZING_BELOW_EXCHANGE_MINIMUM` (le budget de risque est trop petit face au
minimum Kraken). Le prochain levier est la géométrie entrée/sortie (stop 2,5 ATR,
take-profit 2R), pas le seuil de confiance.

**Reste**
- Vérifier l'affichage du dashboard dans un navigateur réel (cartes, SVG, formulaire).
- Rejouer le golden avec `stop_atr_multiple` 3,5 et `take_profit_r_multiple` 3,0 pour
  voir si les quatre stops étaient du bruit H4 ou une mauvaise entrée.
- Étape 2.3 : `shadow_trades` (migration 0006, le numéro 0005 est pris par
  `runtime_settings`).

---

## 2026-11-04 · 14:10 — Le LLM peut acheter, vendre et arrêter (D-043)

**Construit**
- `app/engine/entry_rule.py` : règle pure de pullback EMA50 dans une tendance
  (prix > EMA200 + marge, EMA50 > EMA200, RSI 40-65, ATR dans la bande, pas de couteau).
  Elle décide **quand** le modèle est consulté, pas ce qu'il doit répondre.
- `app/engine/exit_guard.py` : garde-fou pur de sortie. Un SELL ou un HALT du modèle ne
  peut que solder une position existante, jamais créer un short, jamais dépasser la
  quantité détenue. Seuils séparés (0,55 pour SELL, 0,80 pour HALT).
- Action `HALT` dans le schéma LLM et le prompt (v2) ; migration 0004
  (`signal_action.HALT`, `order_purpose.LLM_EXIT`).
- Orchestrateur : le LLM est consulté à chaque bougie clôturée pendant une position ;
  SELL solde au prix courant, HALT solde puis force `EMERGENCY_HALT`. Le bouton rouge
  2FA reste l'override manuel.
- Backtest : `_simulate_trade` bougie par bougie, stop/TP **avant** le LLM, puis
  SELL/HALT à la clôture ; commande `scripts/backtest.py measure` sur les 7 paires.

**Vérifié** (commandes réelles)
```
pytest                        → 386 passed
db_migrate.py apply           → 0004 appliquée (48 ms)
db_migrate.py verify          → 25 relations, 5 vues, 16 partitions, OK
backtest.py record            → golden ré-enregistré : 26 décisions, 0 BUY, 0 trade
backtest.py replay            → 3 tests de régression verts
```

**Constat mesuré** — BTC/EUR, 150 bougies H4, politique règle + LLM :
la règle a déclenché 26 fois, le modèle a répondu **HOLD 26 fois** (confiance 0,40 à
0,90), aucun achat. Le plancher à 0,60 n'est donc plus le blocage : c'est le modèle
lui-même qui refuse le pullback. Le contrefactuel « acheter à chaque refus » perd
−3,50 EUR sur la fenêtre ; ses HOLD étaient justifiés. Le seuil n'est pas le problème,
la calibration du prompt ou le choix de la règle le sont.

**Mesure 7 paires** (BTC, ETH, ADA, DOGE, PAXG, HBAR, BNB ; 150 bougies H4) :
**46 déclenchements, 46 HOLD, 0 BUY, 0 trade**. Le buy & hold est négatif sur les sept
paires (−3,96 % à −25,06 %). Contrefactuels : −3,50 EUR BTC, −0,11 EUR ETH, −0,16 EUR
BNB ; ADA et HBAR n'ont même pas de contrefactuel finançable. Le modèle est capable
d'acheter — il ne le fait pas, et sur cette fenêtre il a eu raison.

**Décidé** : D-043 (le LLM déclenche dans un cadre déterministe, ne dimensionne rien,
SELL/HALT gardés). Le plancher `micro` passe à 0,60 pour rendre un BUY possible ; à
0,85 il était mathématiquement impossible.

**Reste** : calibrer le prompt pour définir explicitement le pullback comme setup
d'achat (ou accepter que le LLM ne trade pas dans ce régime), puis 2.3
(`shadow_trades`, migration 0005) et 2.4. Aucun argent réel, aucun ordre envoyé.

---

## 2026-11-04 · 12:50 — Réconciliation exchange, drawdowns prouvés, une décision par bougie

**Construit**
- `app/runtime/reconciliation.py` : planificateur pur (positions en base, ordres
  ouverts, soldes) qui distingue stop armé, stop absent, stop trop petit ou trop bas,
  et solde insuffisant. `scripts/reconcile.py` exécute l'audit en lecture seule.
- `scripts/verify_drawdowns.py` : jeu de données figé écrit puis annulé, comparaison
  exacte avec un calcul manuel.
- `app/runtime/scheduler.py` et `python -m app.main --serve` : cycles alignés sur les
  clôtures H4. Garde `last_signal_at()` dans l'orchestrateur : une bougie déjà traitée
  est sautée, même après redémarrage.

**Vérifié** (commandes réelles)
```
reconcile.py                        → mode PAPER · positions 0 · ordres distants 0 · 9.37 EUR, exit 0
verify_drawdowns.py                 → 20,00 % / 40,00 % / 60,00 % exacts, transaction annulée
app.main --once --no-warmup         → 7/7 « bougie clôturée à 08:00 UTC déjà évaluée », 0 signal, 0 LLM
app.main --serve --serve-cycles 1   → même résultat, sans erreur
pytest                              → 354 passed
```

**Constat** : `--cycles --interval 60` redemandait la même bougie H4 toutes les
minutes. Corrigé sans migration : le dernier signal en base suffit à savoir qu'une
bougie a été traitée. Le sens de l'erreur reste prudent — manquer une bougie est
acceptable, la trader deux fois ne l'est pas.

**Décidé** : D-040 (la réconciliation constate, l'exécuteur live applique), D-041
(une bougie = une évaluation), D-042 (drawdowns sur transaction annulée).

**Reste** : l'application du plan de réconciliation (liquidation/annulation) exige
l'exécuteur live, qui n'est pas écrit et attend une revue ; puis 2.3 (résultat des
trades refusés) et 2.4 (rapport de phase).

---

## 2026-11-04 · 12:05 — Backtest historique et régression récurrente

**Construit** : `app/backtest/` (rejeu sans lookahead, réutilise `build_snapshot`,
`evaluate`, `PaperBroker`), golden de décisions, CLI `scripts/backtest.py`
(record / replay / watch / scénario de seuil), veille `scripts/backtest_watch.sh`,
régression dans pytest et dans le crochet pre-commit, rendez-vous hebdomadaire.

**Mesuré** — BTC/EUR, 2026-10-10 → 2026-11-04, `qwen3.5:9b`, profil `micro` :

```
bougies                 150 · décisions 45 (BUY 27, HOLD 18)
appels approuvés        0
rejets                  CONFIDENCE_TOO_LOW 27, ACTION_IS_NOT_BUY 18
trades                  0 · PnL 0,00 EUR
buy & hold              -6,15 %
contrefactuel           -5,94 EUR (acheter à chaque refus)
latence médiane         1,25 s
```

**Constat** : le modèle plafonne à 0,72 de confiance sur les BUY, le profil exige
0,85 → aucun achat ne peut passer. Scénario à 0,70 : 2 trades, 2 pertes,
−0,25 EUR (−2,68 %), 9 refus de dimensionnement. Aucun edge démontré sur cette
fenêtre ; le seuil ne doit pas être baissé sans nouvelle mesure.

**Vérifié** : golden rejoué en 0,8 s, 12/12 décisions témoins identiques, pre-commit
ajouté pour `backend/app/`, risque et prompt.

**Décidé** : D-039 (golden déterministe + veille tolérante).

---

## 2026-11-04 · 11:55 — Documentation remise à niveau

`AGENTS.md` annonçait encore « phase 1 non commencée », l'absence de serveur HTTP et
142 tests. Réécrit : 5 étapes sur 11, moteur papier, API et dashboard, règle sur les
secrets (`.env` et `.env.local`), règle sur l'exposition du dashboard, carte du dépôt
à jour, pièges Ollama et réseau, prochaine action 1.7.

Alignés aussi : `docs/ARCHITECTURE.md` (337 tests au total), `docs/ROADMAP.md`
(18 tests Node + `manage.sh`), `backend/README.md` (gestion des processus),
`dashboard/README.md` (start via le script).

**Vérifié** : `bash scripts/check.sh` → **TOUT EST VERT**, y compris le contrôle du
nombre de tests annoncé dans `AGENTS.md`.

---

## 2026-11-04 · 11:40 — Script de gestion start/stop/restart

`scripts/manage.sh` pilote `api`, `dashboard` ou `all` : `start`, `stop`, `restart`,
`status`, `logs`. Processus détachés (`nohup`), fichiers PID et journaux dans
`scripts/.run/` (ignoré par git). Avant tout `kill`, la ligne de commande du PID est
vérifiée ; un port occupé bloque le démarrage ; les trois secrets de l'API sont
contrôlés avant lancement.

**Vérifié** (vraies commandes, processus réels) :

```
start all          → api PID 1065855, dashboard PID 1065898
curl               → api 401, dashboard 200 (page de login)
start all (bis)    → « déjà » pour les deux, aucun doublon
restart dashboard  → arrêt puis nouveau PID 1069406
stop api           → api injoignable, dashboard toujours en cours
start api          → OK
stop all           → ports 8080 et 8081 libres, PID supprimés
PID périmé 999999  → fichier ignoré et supprimé, rien tué
port 8081 occupé   → « port déjà utilisé », exit 1, dashboard non démarré
PID recyclé        → avertissement, processus innocent laissé vivant
```

**Décidé** : D-038 (vérification du PID avant `kill`).

---

## 2026-11-04 · 10:50 — Dashboard exposé sur 0.0.0.0

À la demande de Seb : le dashboard écoute sur `0.0.0.0:8081` via `dashboard/.env`.
Garde-fou ajouté : toute interface hors boucle locale exige
`DASHBOARD_ALLOW_REMOTE=true`, sinon le serveur refuse de démarrer. Il avertit que le
mot de passe et le code Authy circulent en clair sans TLS. L'API reste sur
`127.0.0.1:8080` — le dashboard est le seul point d'entrée réseau.

**Vérifié** :

```
ss -ltn                      → LISTEN 0.0.0.0:8081
http://127.0.0.1:8081/       → 302 /login
http://192.168.1.49:8081/    → 302 /login
login via l'IP LAN           → 302 / · cookie posé
status via l'IP LAN          → 200 · IDLE · 9.37
pause / resume via l'IP LAN  → 200 · LOCKED_CIRCUIT_BREAKER / IDLE
node --test                  → 18 passed
```

**Décidé** : D-037 (deux gestes pour exposer, API maintenue sur la boucle).

**Reste** : TLS ou tunnel avant tout usage hors réseau local, et le panic réel.

---

## 2026-11-04 · 10:20 — Dashboard Node.js

**Construit** — interface de supervision zéro dépendance (`node:http`, `fetch`,
`node:test`), client mince de l'API :

```
dashboard/server.js       sessions, proxy API, SSE, en-têtes de sécurité
dashboard/public/         index, login, app.js, style.css (aucun framework)
dashboard/test/           15 tests sur une fausse API
```

Le JWT reste dans le processus Node. Le navigateur ne reçoit qu'un cookie
`HttpOnly` / `SameSite=Strict` de 15 minutes, et le panic-sell redemande un code
Authy frais. Le flux temps réel est du SSE : le serveur interroge l'API toutes les
2 secondes, le navigateur n'a besoin d'aucune bibliothèque.

**Vérifié bout en bout** (vraie API, vraie base, vrai serveur Node) :

```
racine          302 → /login
login           302 → / · cookie tn_session posé
page            200 · HTML servi
status          200 · IDLE · équité 9.37
pause           200 · LOCKED_CIRCUIT_BREAKER
resume          200 · IDLE
panic           200 · EMERGENCY_HALT (aucune position à liquider)
resume (post)   200 · IDLE
SSE             data: {"mode":"PAPER","state":"IDLE",...}
node --test     15 passed
pytest          319 passed
```

**Décidé** : D-036 (client mince, cookie HttpOnly, SSE, zéro dépendance).

**Reste** : le panic-sell réel et le kill-switch réel — donc l'exécuteur live, qui
attend un feu vert explicite.

---

## 2026-11-04 · 09:50 — API d'administration

**Construit** — FastAPI, trois preuves pour entrer, aucune documentation publiée :

```
app/api/security.py   scrypt + JWT HS256 15 min + TOTP ±1 pas anti-rejeu + limiteur
app/api/main.py       login, status, pause, resume, panic, historique, WebSocket
app/api/service.py    sérialisation sans flottants (Decimal → str)
scripts/hash_password.py   hash du mot de passe admin
scripts/totp_setup.py      secret TOTP + QR code (Authy, Aegis...)
```

Le panic-sell exige un code TOTP **frais** en plus de la session : une session volée ne
suffit pas à liquider. Le WebSocket s'authentifie par un premier message, pas par
l'URL — un jeton en query string finit dans les journaux. Swagger est désactivé.

**Vérifié sur un vrai serveur** (uvicorn, vraie base, secrets temporaires en
environnement — pas dans `.env`) :

```
login           200 · expire en 900 s
status          200 · IDLE · équité 9.37
pause           200 · LOCKED_CIRCUIT_BREAKER
resume          200 · IDLE
panic           200 · state EMERGENCY_HALT (aucune position à liquider)
resume (post)   200 · IDLE
pytest          318 passed
```

**Décidé** : D-034 (trois preuves, pas de docs, WS hors URL), D-035 (pause = état
bloqué, reprise uniquement depuis un état bloqué).

**Reste** : le dashboard (le flux WebSocket est prêt) et le panic-sell réel.

---

## 2026-11-04 · 19:20 — Écrémage et kill-switch

**Profit Sweeper** — à chaque clôture gagnante, 30 % du gain net part en réserve
virtuelle. `app/engine/sweep.py` calcule, l'orchestrateur écrit. Trois cas :

```
perte ou break-even   → aucune ligne (la contrainte SQL realized_net_pnl > 0 l'impose)
gain 0,20 EUR         → 0,06 EUR calculé < seuil 1,00 → SKIPPED_BELOW_MINIMUM
gain >= 3,33 EUR      → 1,00 EUR écrémé → SIMULATED, cash réduit, réserve augmentée
```

La réserve est `SUM(swept_amount)` des lignes `SIMULATED`/`SUCCESS`. Elle sort du
capital de trading (le dimensionnement en tient compte) mais reste dans l'équité :
l'argent n'est plus risqué, il n'est pas perdu.

Les reports s'accumulent : 0,06 reporté + 0,06 du trade suivant = 0,12 ≥ 0,10 →
écrémage exécuté, reports antérieurs soldés. Vérifié en base : 0 → 0,006 → 0.

**Kill-switch** — `scripts/kill_switch.py`, processus séparé, fonctionne backend
arrêté. Il liquide au prix courant avec slippage et frais, annule le stop armé, écrit
un ordre `EMERGENCY_EXIT`, passe la position en `EMERGENCY_LIQUIDATED` et force
`bot_state` en `EMERGENCY_HALT`. `--dry-run` montre sans modifier. Le mode `live` est
refusé : le chemin d'envoi réel n'est pas câblé, et un kill-switch à moitié réel serait
plus dangereux que pas de kill-switch.

**Vérifié sur le vrai schéma** (transaction annulée ensuite, base intacte) :

```
liquidation   → BTC/EUR 89,955 · net -0,484789 · 1 ordre annulé
état          → EMERGENCY_HALT
position      → EMERGENCY_LIQUIDATED / EMERGENCY_KILL
écrémage      → SIMULATED 0,06 · SKIPPED 0,006 (seul le premier compte)
réserve       → 0,06 · 2 lignes profit_sweeps · rollback OK
scripts/kill_switch.py --dry-run → aucune position, exit 0
pytest        → 278 passed
```

**Décidé** : D-032 (écrémage virtuel, réserve comptable), D-033 (kill-switch = override
humain, hors graphe et hors pare-feu).

**Reste** : le kill-switch réel (annulation + vente Kraken) et l'API d'administration.

---

## 2026-11-04 · 18:10 — Le moteur papier tourne de bout en bout

**Construit** — la tranche verticale complète, de la bougie au fill simulé :

```
app/market/feed.py        bougies clôturées, EMA200/50, ATR, RSI14, MACD, carnet
app/llm/client.py         API native Ollama, schéma contraint, repli HOLD, audit
app/db/repository.py      signals, évaluations, positions, ordres, équité, état
app/engine/machine.py     graphe d'états explicite, transitions interdites refusées
app/execution/paper.py    slippage, frais taker, gaps, stop prioritaire sur le TP
app/runtime/orchestrator.py  un cycle = une décision, jamais deux
app/main.py               --once / --cycles / --status, papier uniquement
```

**Premier cycle réel** (Kraken + Supabase, 7 paires) :

```
signaux 7 · évaluations 0 · approuvés 0 · replis LLM 0
BTC/EUR HOLD 0.95 · ETH HOLD 0.95 · ADA HOLD 0.95 · DOGE HOLD 0.95
PAXG HOLD 0.75 · HBAR HOLD 0.95 · BNB HOLD 0.85
```

Tous HOLD parce que le prix est sous l'EMA200 H4 : c'est le filtre de tendance qui
parle, pas une panne. Aucun ordre, aucune position.

**LLM mesuré** — `qwen3.5:9b` met 6,3 s avec réflexion, **1,0-1,5 s avec `think=false`**.
L'API compatible OpenAI d'Ollama ignore `think` et `format` ; le client est passé à
l'API native `/api/chat` avec schéma de décodage contraint. Délai porté à 8 s : à 4 s,
100 % des appels basculaient en repli.

**Intégration base réelle** — un cycle complet avec décision approuvée a écrit signal,
évaluation, position, ordres et instantané d'équité, puis la transaction a été annulée.
Les casts d'énumérations, JSONB, UUID et NUMERIC sont donc validés sur le vrai schéma,
pas seulement sur des doubles.

**Vérifié**
```
python -m app.main --once       → 7 signaux persistés, état IDLE → IDLE, 32,8 s
python -m app.main --status     → signaux lisibles, aucune décision, aucune position
pytest                          → 263 passed
écritures SQL                   → signal, évaluation, position, ordre, clôture : OK
cycle approuvé en transaction   → position créée puis annulée : OK
```

**Décidé** : D-028 (LLM natif, 8 s), D-029 (papier pessimiste), D-030 (HOLD hors
pare-feu), D-031 (ledger dans `equity_snapshots`).

**Reste** : câbler l'envoi réel (le module Kraken construit un bracket, aucun chemin ne
l'appelle), la réconciliation exchange (1.7), le sweep (1.9), l'API (1.10), le
kill-switch (1.11). Le mode `live` refuse de démarrer tant que ces briques manquent.

---

## 2026-11-04 · 17:20 — Clé corrigée, univers de 7 paires

**Clé Kraken** — Seb a retiré `Withdraw Funds`, `Deposit Funds` et `Earn`. Vérifié par
`GetApiKeyInfo` : `query-funds`, `query-open-trades`, `query-closed-trades`,
`modify-trades`, `close-trades`, `query-ledger`, `export-data`. Le garde-fou passe.

**Mon erreur, corrigée** — j'avais annoncé « aucune IP allowlist » : l'API renvoie
`ip_allowlist` en snake_case, je lisais `ipAllowlist` (la forme de la doc). La restriction
était bien en place (`82.65.136.32/32`). Le nom de champ est maintenant lu dans les deux
formes, et un test le fige.

**Question « d'autres cryptos ? »** — oui, et c'est calculable. Scan de tout l'univers EUR
(spot, actif, liquidité ≥ 100 k EUR, stablecoins exclus), ATR14 H4 réel sur les 30 plus
liquides :

```
10 paires tradables à 9,37 EUR en micro :
BTC, ETH, XRP, TRX, ADA, LINK, DOGE, PAXG, HBAR, BNB

Les alts moins connues sont hors budget :
NEAR 17,80 · ZRO 20,94 · TAO 12,90 · ONDO 15,03 · ARB 14,94
```

Ce n'est pas la notoriété qui bloque, c'est l'ATR : 2 à 4 % de volatilité élargissent le
stop, donc l'équité requise. À 9,37 EUR, on peut trader des alts, mais pas les plus
volatiles.

**Univers retenu** — 7 paires avec au moins 0,4 EUR de marge : `BTC/EUR`, `ETH/EUR`,
`ADA/EUR`, `DOGE/EUR`, `PAXG/EUR`, `HBAR/EUR`, `BNB/EUR`. `XRP`, `TRX` et `LINK`
passent à 0,03-0,23 EUR près, écartées : elles basculeraient au premier souffle d'ATR.
PAXG (or tokenisé, ATR 0,77 %) est conservée comme paire la plus stable de l'univers.

**Écrit**
- `check_kraken.py --scan` : scan reproductible de l'univers, avec équité requise.
- `KeyAudit` : permissions + `ip_allowlist` + `nonce_window`, au lieu d'un simple set.
- `backend/.env` : 7 paires, profil micro, Kraken.
- 2 tests sur les deux formes du nom de champ IP.

**Vérifié**
```
check_kraken.py --permissions   → OK, 7 permissions, IP 82.65.136.32/32
check_kraken.py --scan          → 46 candidates, 10 tradables, 7 retenues
check_kraken.py --affordable    → 7/7 OK, équité requise 7,74 à 8,91 EUR
pytest tests/test_kraken_adapter.py → 22 passed
```

**Décidé** : D-027.

---

## 2026-11-04 · 16:10 — Compte de 9,37 EUR : profil micro et préflight de faisabilité

**Décision de Seb** — ne pas ajouter de capital. Le code doit donc fonctionner avec
9,37 EUR, ou dire précisément pourquoi il ne peut pas.

**Mesure** — le blocage n'est pas le plafond d'exposition (20 % = 1,87 EUR), c'est le
budget de risque face au minimum d'ordre. Avec un ATR H4 réel et un stop à 2,5 × ATR :

| Paire | Min ordre | Équité requise à 0,5 % | à 1,75 % |
|---|---|---|---|
| BTC/EUR | 4,18 EUR | 25,00 EUR | 8,36 EUR |
| ETH/EUR | 4,12 EUR | 30,49 EUR | 8,71 EUR |
| SOL/EUR | 4,13 EUR | 38,96 EUR | 11,13 EUR |

Au profil prudent, aucune paire n'est tradable. Le minimum d'ordre risquerait 1,33 % à
2,08 % de l'équité, pas 0,5 %.

**Écrit**
- `app/engine/affordability.py` : module pur qui calcule le minimum d'ordre, le risque
  qu'il représente, l'équité requise et la contrainte bloquante (`risk`, `exposure`,
  `absolute_cap`).
- Preset `micro` : risque 1,75 %, exposition 50 %, confiance 0,85, drawdown 8 %/15 %/20 %.
  Un test vérifie que le drawdown journalier reste ≥ 2 × le risque par trade, sinon une
  seule perte verrouillerait la journée.
- `backend/.env` (non secret, ignoré par git) : `RISK_PROFILE=micro`, `EXCHANGE_ID=kraken`,
  `BTC/EUR` et `ETH/EUR`. `SOL/EUR` exclu — il manque 1,76 EUR.
- `check_kraken.py --affordable`, avec lecture du solde en lecture seule.
- 6 tests d'affordabilité, dont un qui vérifie que la prédiction correspond au refus réel
  du pare-feu (`SIZING_BELOW_EXCHANGE_MINIMUM`).

**Vérifié**
```
check_kraken.py --affordable                        → BTC 8,36 · ETH 8,71 · OK
check_kraken.py --affordable --profile prudent      → 25,00 / 30,49 / 38,96 · tout refusé
check_kraken.py --affordable --symbol SOL/EUR       → manque 1,76 EUR
load_settings()                                     → micro, kraken, BTC/EUR, EUR, 0.0052
pare-feu rejoué sur la H4 du 29/10 16:00 UTC        → APPROUVÉ, 4,68 EUR, risque 0,12 EUR
```

**Exemple rejoué (données réelles, aucun ordre)** — `BTC/EUR` clôture 73 171,80 au-dessus
de l'EMA200 H4, ATR14 H4 749,34 : quantité 0,00006402 BTC (4,68 EUR, 50 % de l'équité),
stop 71 298,40, TP 76 918,60, risque effectif 0,1199 EUR (1,28 %). Le filtre de tendance
refuse le marché actuel (prix sous l'EMA200), pas la taille.

**Décidé** : D-025, D-026.

**Perte maximale par trade** : 0,16 EUR. Aucun ordre envoyé, aucun exécuteur n'existe.

---

## 2026-11-04 · 15:30 — Kraken : brief corrigé, adaptateur écrit, clé refusée

**Contexte** — brief de « migration Binance → Kraken » reçu. Vérification des prémisses
avant d'écrire : le brief vise `CCXTOrderExecutor`, `DataFeed` et `app/core/config.py`,
qui n'existent pas. Ce n'est pas une migration, c'est la première implémentation de la
couche exchange.

**Découverte de sécurité** — `.env.local` contient désormais une clé Kraken (ajoutée
depuis la session du matin). Elle authentifie, mais `GetApiKeyInfo` renvoie
`withdraw-funds`, `add-funds`, `earn-funds`, `export-data`… et **aucune IP allowlist**.
Le garde-fou la refuse. Compte : 9,37 EUR. Aucun ordre envoyé.

**Le brief, confronté au réel (CCXT 4.5.91)**
1. `params={"stopPrice": …}` produit `ordertype=stop-loss` **sans prix**. Le paramètre lu
   est `stopLossPrice`. Un stop sans prix = position nue ou rejet.
2. `float(...)` sur la précision viole la règle `Decimal` (D-007).
3. `fee_buffer_pct` valait 0,2 % : tarif Binance. Kraken prend 0,26 %/côté, donc 0,52 %
   l'aller-retour → D-021.
4. `adjustForTimeDifference` ne règle pas les nonces ; le compteur CCXT est par instance,
   donc bot + kill-switch sur la même clé = collisions (docstring `incrementing_nonce`).
5. Le TP ne peut pas tenir dans le `close` : un seul conditionnel par ordre.
6. Les WebSockets temps réel contredisent la règle des bougies clôturées.
7. `CryptoFacilities/REST-v3-Python` est l'API **futures** (2021), pas le spot.

**Écrit**
- `app/exchange/kraken.py` : marchés → `ExchangeConstraints` en `Decimal`, formatage qui
  refuse tout dépassement, bracket `close`/`stop-loss` exigeant une `RiskDecision`
  approuvée, permissions fail-closed.
- `scripts/check_kraken.py` : marchés sans clé, permissions avec clé.
- `settings.py` : alias `KRAKEN_*` choisis selon `EXCHANGE_ID`, frais par exchange,
  devise de cotation déduite du symbole, liste de paires.
- `docs/KRAKEN.md` : la spec corrigée, avec les requêtes réelles en preuve.

**Défaut trouvé par un test** — la comparaison de permissions par sous-chaînes faisait
passer `query-closed-trades` pour un droit d'annulation (« closed » contient « close »).
Remplacée par une comparaison de jetons exacts (D-022).

**Vérifié**
```
check_kraken.py --markets      → BTC/EUR, ETH/EUR, SOL/EUR actifs, min 0,45 EUR,
                                 tick 0,1 / 0,01, taker 0,26 %
check_kraken.py --permissions  → ÉCHEC attendu : withdraw-funds présent
fetch_balance (lecture)        → 9,37 EUR disponibles, 1 470 marchés chargés
pytest                         → 203 passed (dont 20 Kraken, 7 settings)
```

**Décidé** : D-020 à D-024.

**Reste** : remplacer la clé Kraken (sans retrait, IP allowlist), puis l'envoi réel et
la réconciliation.

---

## 2026-11-04 · 14:20 — Clé Binance vérifiée, index du code généré

**Contexte** — reprise du dépôt : lecture complète des trois specs périmées, de
`AGENTS.md`, des quatre documents de suivi, du pare-feu et de la configuration.
Deux demandes : indexer le code pour chaque étape à venir, puis tenter une connexion
Binance avec les clés existantes.

**Index** — `scripts/index_codebase.py` génère `docs/CODE_INDEX.md` depuis les sources
(AST Python + regex SQL) : modules, classes, méthodes avec numéros de ligne, migrations
et objets créés, comptage des tests. Il n'est pas écrit à la main, sinon il mentirait
au premier commit. Deux modes : écriture et `--check`. `scripts/check.sh` le vérifie
désormais en section 6.

**Piège rencontré pendant l'indexation** — un comptage statique des `def test_*`
annonçait **73** tests alors que pytest en collectait **167** : `parametrize` multiplie
les cas d'une même fonction. Le générateur demande donc la mesure à
`pytest --collect-only` et retombe sur le comptage statique, explicitement étiqueté,
seulement si pytest est absent. Un index faux est pire que pas d'index.

**9 tests ajoutés** (`tests/test_check_exchange.py`) pour figer le verdict de la sonde,
dont la régression de D-018 : une clé saine ne doit pas être condamnée parce que le
compte, lui, peut retirer. Suite finale : **176 cas**.

**Sonde Binance** — `backend/scripts/check_exchange.py` : lecture seule (aucun ordre,
aucun transfert), signature HMAC-SHA256, décalage d'horloge recalculé depuis
`/api/v3/time`, verdict fail-closed. Deux réseaux et un symbole testés : compte mainnet,
compte testnet, filtres BTC/USDT.

**Résultat mesuré**
```
clé : 64 caractères (valeur non affichée)
[OK   ] mainnet — clé lecture + trading spot, retraits désactivés
        canTrade=True canWithdraw=True canDeposit=True type=SPOT
        apiRestrictions : enableReading=True enableSpotAndMarginTrading=True
                          enableWithdrawals=False ipRestrict=True
        soldes non nuls : aucun (compte vide)
[ÉCHEC] testnet — HTTP 401 · code -2015 · Invalid API-key, IP, or permissions
[OK   ] marché — BTCUSDT TRADING · prix 78 412 USDT
        tick=0.01 pas=0.00001 min_qty=0.00001 min_notional=5 USDT
```

**Deux enseignements**
1. Les clés sont **mainnet**, pas testnet. La question n°1 de la feuille de route est
   levée ; une clé testnet dédiée reste à créer pour la phase 3.
2. `canWithdraw=True` au niveau du compte n'est **pas** la permission de la clé.
   `apiRestrictions.enableWithdrawals=false` est la valeur qui fait foi. Confondre les
   deux condamne une clé saine et transforme un garde-fou en fausse alerte → D-018.

**Vérifié**
```
backend/.venv/bin/python scripts/check_exchange.py --market → exit 0, mainnet + filtres OK
backend/.venv/bin/python scripts/index_codebase.py       → 309 lignes, 176 cas collectés
backend/.venv/bin/python scripts/index_codebase.py --check → « à jour »
backend/.venv/bin/python -m pytest                       → 176 passed
bash scripts/check.sh                                    → VERT (une alerte AGENTS.md protégée)
```

**Décidé** : D-018 (autorité de `apiRestrictions`), D-019 (index généré et vérifié).

**Reste** : porter le refus de boot de 1.1 dans un point d'entrée qui n'existe pas
encore ; le compte mainnet est vide, donc aucun montant n'est engagé.

---

## 2026-11-04 · 09:05 — Audit à froid : verdict et corrections

**Méthode** — un agent séparé, sans aucun accès à l'historique de la conversation, a relu
le dépôt seul et répondu à quatre questions : ce que fait le projet, quelles garanties de
sécurité il a trouvées, l'état exact, la prochaine action. Puis il a listé tout ce qui
l'avait obligé à deviner.

**Verdict** : `pret_avec_reserves`. 18 contradictions documentaires, 7 lacunes, 10 gestes
à risque identifiés. Il a trouvé **quatre vrais défauts** qu'aucun test n'attrapait.

**Défauts de code corrigés**
1. `TRADING_MODE=testnet` + `EXCHANGE_SANDBOX_MODE=false` chargeait **sans erreur** :
   ordres réels étiquetés `TESTNET` dans le ledger. Le verrou ne couvrait que `live`.
   → D-015, 3 tests ajoutés.
2. `evaluate()` levait sur un horodatage naïf (`TypeError`) et sur `Decimal('NaN')`, qui
   n'est jamais `<= 0` et traversait donc tous les filtres. Le module promettait pourtant
   de ne jamais lever. → validation en entrée + enveloppe `INTERNAL_ERROR`, 7 tests.
3. `risk_evaluations` imposait `market_price > 0` en NOT NULL : un refus précoce
   (`MALFORMED_INTENT`, `INVALID_MARKET_DATA`) ne pouvait pas être journalisé, alors que
   la phase 2 exige de tracer tous les refus. → colonnes nullables + contrainte
   « contexte obligatoire seulement si accepté » (migration 0003).
4. `bot_state` était un singleton tous modes confondus : passer en `LIVE` héritait du
   plus-haut d'équité de la simulation, donc d'un verrou permanent. → une ligne par mode.

**Contradictions documentaires corrigées**
nombres de tests faux dans quatre fichiers, phase 1 déclarée « en cours » alors que ses
11 étapes étaient toutes à zéro, tableau des filtres incomplet (deux codes manquants),
D-004 qui parlait encore de 1 %, « toutes les tables portent `mode` » alors que
`schema_migrations` n'en a pas, crochet `pre-commit` annoncé comme scannant les `.md`
alors qu'il les excluait, renvois de bannière imprécis.

**Fait aussi** : `check.sh` vérifie désormais que le nombre de tests annoncé dans
`AGENTS.md`, `docs/ARCHITECTURE.md` et `backend/README.md` correspond au réel — c'est ce
qui aurait attrapé la dérive de chiffres sans intervention humaine.

**Vérifié**
```
pytest                       → 167 passed (129 pare-feu, 15 contrat, 13 config, 10 base)
db_migrate.py apply          → 0003_audit_fixes.sql en 164 ms
db_migrate.py verify         → 25 relations, 5 vues, 16 partitions
bot_state                    → PAPER / TESTNET / LIVE, colonne id supprimée
v_system_health              → 3 lignes, compteurs filtrés par mode
```

**Reste en attente** : `AGENTS.md` n'a pas pu être mis à jour — l'écriture sur ce fichier
est protégée par une demande d'approbation qui a expiré. Il annonce encore 142 tests et
une règle 2 absolue qui contredit l'exception des sorties d'urgence. `check.sh` le signale
en rouge tant que ce n'est pas corrigé. Le reste du dépôt est cohérent.

---

## 2026-11-04 — Documentation de reprise durcie

**Question posée** : « si une IA reprend le projet, elle comprendra tout sans souci ? »
Réponse honnête : non. Trois pièges ont été identifiés et corrigés.

**Les trois pièges**
1. Les trois `PROMPT_*.md` d'origine étaient toujours là, non marqués, et **contredisaient
   l'implémentation** (TimescaleDB, codes de rejet, états, colonnes). Un repreneur les
   aurait pris pour la référence.
2. Rien ne disait où chercher en arrivant : pas de fichier `AGENTS.md`, aucune carte des
   modules, aucune liste de ce qui existe réellement.
3. L'ordre d'autorité entre documents était une phrase perdue dans `DECISIONS.md`, sans
   application mécanique.

**Fait**
- `AGENTS.md` : règles non négociables, ordre d'autorité, carte du dépôt, pièges de
  l'environnement, prochaine action.
- `docs/ARCHITECTURE.md` : flux de décision, tableau « ce qui existe / ce qui n'existe
  pas », les 15 filtres, modèle de données.
- Bannière « DOCUMENT HISTORIQUE — PÉRIMÉ » en tête des trois specs d'origine.
- `backend/tests/test_schema_contract.py` : lit le SQL sur disque et le compare aux
  `StrEnum` Python. Une divergence entre l'ENUM `risk_rejection_code` et le code ne peut
  plus être committée.
- `scripts/check.sh` : vérifie outillage, secrets, tests, migrations et cohérence
  documentaire en une commande, avec un message explicite par ligne rouge.

**Vérifié**
```
bash scripts/check.sh
  → outillage Python 3.15.2 / node v26.13.0
  → .env.local ignoré, crochet actif, non suivi
  → 157 passed (dont 15 de contrat de schéma)
  → 2 migrations appliquées, aucune en attente
  → documentation complète → TOUT EST VERT
```

**En cours** : audit à froid par un agent sans contexte, chargé de lire uniquement le
dépôt et de signaler ce qui reste ambigu. Résultat consigné ci-dessous à réception.

---

## 2026-11-04 — Clés Binance raccordées, outillage à jour, suivi de projet

**Fait**
- Le code accepte désormais les noms `BINANCE_API_KEY` / `BINANCE_SECRET_KEY` du
  `.env.local` (alias de `EXCHANGE_API_KEY` / `EXCHANGE_SECRET`), sans renommer le
  fichier de secrets.
- Python 3.15.2 et Node 26.13.0 LTS installés en espace utilisateur, venv du projet
  reconstruit, tout le code exécuté dessus.
- Création de `docs/ROADMAP.md`, `docs/DECISIONS.md` et de ce journal.

**Vérifié**
```
.venv/bin/python -m pytest                → 142 passed
scripts/db_migrate.py verify              → schéma conforme, 25 relations, 5 vues, 16 partitions
python3 -V (dans le projet)               → 3.15.2
/usr/bin/python3 -V (système, intact)     → 3.12.3
node -v  /  npm -v                        → v26.13.0  /  11.20.0
load_settings()                           → clé API présente (64 car.), secret présent, mode PAPER
```

**Décidé**
- D-012, D-013 (voir `DECISIONS.md`).

---

## 2026-11-04 — Faille d'exposition Supabase fermée

**Constat mesuré, pas supposé**
La clé publique Supabase permet d'interroger le schéma `public` par l'API REST. Les
tables étaient protégées (RLS active, zéro ligne visible), mais **les vues ne l'étaient
pas** : une vue s'exécute avec les droits de son propriétaire et contourne la RLS.
`v_system_health` renvoyait 1 ligne à `anon` alors que `bot_state` n'en renvoyait aucune.

**Fait**
- Migration `0002_lock_public_api.sql` : vues en `security_invoker`, révocation de tous
  les droits de `anon` et `authenticated`, `ALTER DEFAULT PRIVILEGES` pour les objets
  futurs, RLS réappliquée sur toutes les tables.

**Vérifié**
```
SET LOCAL ROLE anon → select … from positions / bot_state / llm_signals / orders /
   profit_sweeps / equity_snapshots / v_*       → privilège refusé sur les 10 relations
rôle postgres (backend)                         → lecture normale, 1 ligne dans bot_state
```

**Décidé** : D-011.

---

## 2026-11-04 — Base de données créée sur Supabase

**Fait**
- Schéma complet appliqué : 9 tables (dont `bot_state`, `equity_snapshots`), 2 tables
  partitionnées par mois, 5 vues analytiques.
- Coureur de migrations avec `status` / `apply` / `verify`, verrou d'advisory lock,
  empreinte SHA-256 de chaque migration.
- Garde-fous portés par la base elle-même : index unique « une seule position ouverte
  par symbole », index du coupe-circuit « max ordres/heure », `positions.take_profit_price`,
  `profit_sweeps.transfer_status` en énumération, colonne `execution_mode` partout.

**Deux surprises rencontrées**
- TimescaleDB n'existe pas sur Supabase en PostgreSQL 17 → réécriture en partitionnement
  natif avec partition `DEFAULT` et fonction `ensure_partitions()`.
- La connexion directe Supabase est **IPv6 uniquement** → repli sur le pooler
  (`aws-0-eu-west-1.pooler.supabase.com`, région trouvée par élimination).

**Vérifié**
```
db_migrate.py apply    → 0001 en 415 ms, 0002 en 59 ms
db_migrate.py verify   → 25 relations, 5 vues, 16 partitions, garde-fou monoposition testé
verify via pooler      → OK également
```

**Décidé** : D-001, D-008, D-010, D-011.

---

## 2026-11-04 — Secrets protégés (trois couches)

**Fait**
- `.gitignore` complet (secrets, venv, données, exports, sauvegardes).
- Crochet `pre-commit` qui refuse un fichier de secrets dans l'index **et** une clé
  collée dans un fichier anodin ; activé par `git config core.hooksPath .githooks`.
- Dépôt git initialisé, `.env.local` vérifié non suivi.

**Vérifié**
```
git check-ignore -q .env.local            → 0 (ignoré)
git ls-files .env.local                   → aucun fichier connu de git
git add -f .env.local && .githooks/pre-commit  → exit 1, « fichier de secrets »
faux sb_secret_… collé dans un .js        → exit 1
commit normal                             → exit 0
```

---

## 2026-11-04 — Pare-feu et configuration

**Fait**
- `risk_gate.py` : module pur (aucune I/O, aucune horloge implicite), 15 étapes de
  filtrage ordonnées, dimensionnement à trois plafonds concurrents, plancher au pas de
  l'exchange, risque effectif toujours ≤ budget.
- `settings.py` : presets de risque, plafonds durs, double verrou d'armement pour
  l'argent réel.
- `demo_guardrails.py` : matrice de décisions lisible sur des chiffres réels.

**Quatre défauts des specs corrigés** (ils auraient coûté de l'argent)
1. Stop calculé sur l'ATR H1 pour une décision H4 → stop dans le bruit.
2. Filtre « falling knife » comparant un pourcentage à un prix → formule inapplicable.
3. Aucun coupe-circuit sur l'écart au plus haut d'équité → rien n'arrête une stratégie
   qui a cessé de fonctionner.
4. Aucune limite d'ordres par heure → un bug de boucle pouvait vider le compte.

**Vérifié**
```
pytest                 → 139 tests, puis 142 après les ajouts de la journée
demo_guardrails.py     → 15 scénarios, refus motivés sur chiffres réels
```

**Décidé** : D-002 à D-009.

---

## 2026-10-30 — Réception des specs

Trois documents fournis : `PROMPT_BACKEND.md`, `PROMPT_DATABASE.md`,
`PROMPT_RISK_GW.md`. Lus intégralement. Le dépôt ne contenait aucun code.

Constat de départ : l'architecture est saine (fail-closed, zéro confiance dans le LLM,
stop distant sur l'exchange, risque fractionnaire fixe), mais les trois documents se
contredisent sur les codes de rejet, les noms de champs et les états, et plusieurs
pièces indispensables manquent (pas de table d'état courant, pas de take-profit, pas
de rattachement des positions à leur décision d'entrée).
