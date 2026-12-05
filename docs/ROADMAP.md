# Roadmap vers le go live définitif

**Version mise à jour le 16 novembre 2026. Statut actuel : NO-GO pour le réel.**

Ce document est la référence unique pour l’avancement, les portes du go live et
les améliorations restantes. Les preuves datées sont conservées dans
[JOURNAL.md](JOURNAL.md) ; le [snapshot SQL vérifié](audits/2026-11-10/paper-roles-verification.json)
confirme les quatorze migrations, les groupes et les contrôles d’intégrité.

État vérifié : lots de sécurité, surveillance et préparation d'exploitation,
1061 tests Python collectés, dont 77 PostgreSQL opt-in ; 34 Node. La revue du
17 novembre a exécuté les 1061 tests sur PostgreSQL jetable ; CI à vérifier pour
chaque candidat.
Supabase trninja est en
0017, droits publics fermés et 324 250 bougies. Seb a retiré le 10 novembre la
sauvegarde complète des prérequis bloquants du démarrage initial, sans ordre ni
position. Le WSL domestique est accessible dans cette session ; la release multi-bougies est installée après authentification sudo opérateur.

Une étape commence avec un statut daté et une entrée dans JOURNAL.md. Elle n’est
validée qu’après une vérification réelle. Les décisions techniques sont dans
[DECISIONS.md](DECISIONS.md).

Objectif final : un bot déployé sur une version figée, dont les ordres, protections,
comptabilité, limites et récupération sont qualifiés sur le compte dédié, puis
observés en réel à budget constant. Le go live ne garantit ni rentabilité future,
ni absence totale de panne.

## Ordre et responsabilités

✅ **Dashboard Kraken réel** *(vérifié le 5 décembre 2026)*
Compte réel, courbes Kraken, sélection de 24 paires et surveillance LIVE
en service. Achats suspendus et zéro ordre au dernier relevé.

🟨 **Observation des exécutions réelles** *(ouverte le 5 décembre 2026)*
Le dashboard permet d’autoriser les achats après confirmation explicite.
Les fills, le rendement et les frais réels du moteur restent à mesurer.

✅ **Moteur PAPER Kraken sur refactor** *(vérifié le 5 décembre 2026)*
Lecture authentifiée du solde EUR, découverte des marchés spot, premier cycle
prospectif et rejeu 90 jours avec coûts. Suite Python complète sur PostgreSQL 17
jetable et golden historique identique.

🟨 **Observation prospective du PoC Kraken** *(commencée le 5 décembre 2026)*
Suivre le rendement net, les refus et les frais sur plusieurs semaines.
Le rejeu initial a clôturé quatre trades, pour −2,06 % net. Le suivi PAPER
local a été arrêté à la demande de Seb le 5 décembre.


✅ **Reprise PAPER après migration 0018** *(17 novembre 2026)* :
préparer une release compatible sans changer la stratégie ni contourner les
contrôles de migrations ou d'identité. `deploy/restore-engine-0018.sh --check`
vérifie la release installée et les 18 empreintes sans toucher aux services.
Seb a installé la release compatible ; moteur actif, premier cycle COMPLETE,
sans position ni achat, heartbeat confirmé. Cycle à 49 s, hors budget de 30 s.

🟨 **Risque PAPER pour les petits budgets** *(commencé le 17 novembre 2026)* :
comparer les niveaux de risque et la faisabilité à moins de 10 EUR, en conservant
les protections et en distinguant les frais, les minima et l'absence de signal.
Mesure publique BTC/ETH/SOL : à 9,37 EUR, 3 % et 50 % suffisent pour les minima
selon les hypothèses datées ; à 5 EUR, 50 % d'exposition les empêche. Scénarios
7,5/10 % hypothétiques : la limite du code reste 5 %, aucune modification appliquée.

✅ **Quota Supabase : surveillance 450 Mo et rétention** *(17 novembre 2026)* :
migration 0018 appliquée, job `pg_cron` toutes les 15 minutes et première exécution
réelle réussie, zéro ligne purgée. Alerte à 390 Mo, nettoyage borné et conservation
des données financières ; essais sous pression sur PostgreSQL jetable. La taille
physique ne peut pas être garantie sous 450 Mo face aux écritures non contrôlées ou
aux pannes. Détails et procédure : `QUOTA_SUPABASE.md`.

✅ **Dashboard : latence, parcours et faisabilité** *(qualifié le 17 novembre 2026)* :
présenter les durées de cycle disponibles, les événements par paire et les éléments
de faisabilité enregistrés, en distinguant données absentes et résultats observés.
Durées des dix cycles et frise par paire vérifiées en navigateur ; faisabilité
historique sur les 50 dernières évaluations vérifiée. Diagnostic courant à la
demande : minima publics, dernier solde et frais enregistrés par le moteur ; seule
la comparaison du solde est évaluée, et suspendue si le relevé a plus d'une heure.
API et dashboard du dépôt redémarrés et vérifiés sur WSL ; douze paires du dernier
cycle et navigateur avec SQL/Kraken réels, session de test injectée. Moteur et
veille inchangés. La release système reste distincte et le maintien autonome du
dashboard n'est pas qualifié.

✅ **Documentation Kraken et petit budget** *(17 novembre 2026)* : premier palier
maker/taker vérifié, défaut de sensibilité maker corrigé à 40 pb ; minima et
limites de la simulation documentés dans `KRAKEN.md`.

🟨 **Évaluer une entrée maker et les frais minimaux** *(constaté le 17 novembre 2026)* :
avant toute utilisation, qualifier en PAPER les non-fills, fills partiels,
annulations et protections, ainsi que la précision et le minimum de frais Kraken
par devise à partir de métadonnées et de reçus. Comparer coûts nets et occasions
manquées ; aucune rentabilité ni activation ne découle de cette étude.

✅ **Nouvelle passe ciblée de dette technique et d'obsolescence** *(17 novembre 2026)* :
trois fonctions non référencées et du code inutilisé retirés, aperçu multi-positions
et cohérence des frais corrigés. Python 3.13.17 et PostgreSQL 17 jetable :
1061 tests réussis ; contrôle global et golden identique. La requalification des
mesures historiques est suivie séparément ci-dessous.

✅ **Audit des frais historiques et rejeux exploratoires** *(17 novembre 2026)* :
chemin des frais mécaniques historiques établi depuis le code de l'époque ; 36
scénarios rejoués et frais contrôlés sur 266 trades. Le taux effectif et les
réponses de l'ancien test LLM restent introuvables : sa qualification à 80 pb
est impossible avec les éléments disponibles. Détails et limites dans
`audits/2026-11-17/FRAIS_ET_OBSOLESCENCE.md`.

🟨 **Redémarrage complet sans mot de passe sudo** *(commencé le 17 novembre 2026)* :
autorisation limitée aux services PAPER installée sur WSL, veille incluse dans la
commande de gestion et démarrage sans mot de passe vérifié sans interruption ;
un redémarrage complet reste à exercer lorsque Seb le souhaitera.

🟨 **Rotation quotidienne des journaux** *(commencé le 17 novembre 2026)* :
fichiers `manage.sh` archivés quotidiennement en `.tgz`, conservation 72 h et
cron utilisateur installé. Les journaux systemd partagés restent à traiter sans
effacer ceux des autres services ; qualification après installation nécessaire.

✅ **Revue approfondie ciblée de dette technique** *(17 novembre 2026)* :
expériences multipositions refusées, rollback en mémoire complet et sélection
causale du carnet historique corrigés ; 1056 tests et golden vérifiés. Fenêtre
de drawdown divergente conservée comme chantier séparé ci-dessous.

🟨 **Harmoniser la fenêtre du drawdown journalier** *(constaté le 17 novembre 2026)* :
PostgreSQL utilise le jour civil de sa session (`date_trunc('day', now())`), le
backtest les 24 heures glissantes et les expériences le jour civil simulé. Une
perte proche de minuit peut donc produire des décisions différentes. Qualifier
la règle retenue, son fuseau, ses effets sur les résultats historiques et les tests
PostgreSQL sur base jetable avant toute installation ou changement financier.

✅ **Ménage ciblé du code** *(17 novembre 2026)* : calculs EMA, PnL et drawdowns
partagés entre les simulateurs, calculs de drawdown répétés supprimés. Contrôle
global vert et golden identique ; les contrats PostgreSQL opt-in restent à rejouer
sur base jetable. Cette revue ne prétend pas épuiser toute la dette technique.

✅ **Accès PowerShell au WSL et état de compatibilité** *(16 novembre 2026)* :
lanceur Windows vers les commandes WSL, statut et cas d'erreur exercés depuis
PowerShell Windows. Exploitation native Windows non portée ni qualifiée ; détails
dans [WINDOWS.md](WINDOWS.md). Les commandes de démarrage et d'arrêt du lanceur
restent à exercer lors d'une recette contrôlée.

✅ **Revue ciblée Python et tests** *(16 novembre 2026)* : collecte MarketIntel,
tri des dates UTC et repli sur horodatage invalide corrigés ; un test de collecte
fusionné avec un scénario plus complet. Contrôle global vert et golden identique ;
77 contrats SQL non exécutés dans cette configuration. Portée et limites au journal.

✅ **Dashboard : news et réponses Qwen visibles** *(16 novembre 2026)* :
vue `/#intel`, titres/extraits/liens liés au digest, réponse finale du 9B,
archives, veto courant expirant et réponses/contexte des signaux de trading.
0017 appliquée, 1050 Python dont 77 SQL, 34 Node, six espaces sur quatre
largeurs Chromium, golden identique et contrôle global verts. Worker/API/
dashboard installés, 27 titres et liens réels ; moteur conservé sans redémarrage.
Preuve : `audits/2026-11-16/market-intel-dashboard-verification.json`.

✅ **Déploiement multi-bougies et MarketIntel PAPER sur Qwen 9B**
*(16 novembre 2026)* : autorisation explicite de Seb pour appliquer
0016, installer le moteur candidat et activer le worker. Précision de Seb :
`qwen3.5:9b` pour trading et veille, aucun téléchargement. 0016 appliquée et
LOGIN privé isolé vérifié ; release installée, worker systemd activé et digest
9B OK sur 25 articles. Premier cycle COMPLETE, sans erreur/achat, rejeu
IDENTICAL sur 181 appels. Preuves : journal et audit de déploiement.

🟨 **Latence des cycles et contention du 9B** *(commencé le 16 novembre 2026)* :
premier cycle installé à 43,5 s pour douze paires, supérieur au budget de
surveillance de 30 s. Budget conservé ; optimiser/mesurer les cycles et la veille
horaire sur WSL avant qualification R3/R5. Nouvelle investigation le 17 novembre :
cycles entre 43 et 51 s et moteur en échec. Le dernier cycle lit 25 séries et
12 carnets sans appel LLM. Candidate locale : lecture du carnet différée jusqu'au
signal ; sonde publique des seules bougies à 28,8 s. Cycle complet, contention,
reprise du moteur et déploiement restent à qualifier ; budget inchangé.

✅ **Macro multi-bougies, résilience OHLCV et MarketIntel — code qualifié**
*(16 novembre 2026)* : macro et cadence H1/H4/D1 indépendantes, défaut H4/200,
retry/cache SQL daté et worker public horaire avec veto systémique. **1036 tests
Python**, dont **73 SQL** sur PostgreSQL 17 local, **33 Node**, navigateur et
golden identique ; contrôle global vert. Sweep BTC/ETH à douze scénarios, aucun
trade, aucune conclusion de rentabilité. La qualification initiale D-097
précède le déploiement D-098 sur le 9B, vérifié ci-dessus.
Guide : `MULTI_BOUGIES_ET_MARKET_INTEL.md`, D-097.

✅ **Évaluation et refonte du dashboard v3** *(16 novembre 2026)* :
synthèse opérationnelle, surveillance distincte de l’API, motifs sur sept jours,
journal filtrable, inspection/diagnostics et export des sources exactes.
33 Node, Chromium sur cinq espaces et quatre largeurs, contrôle global vert sur
PostgreSQL jetable. Dashboard du dépôt relancé et assets HTTP vérifiés sur 8081 ;
API et moteur inchangés. Rapport : `audits/2026-11-16/dashboard-review.md`.
Le dashboard reste un processus de session, sa supervision systemd n’est pas qualifiée.

✅ **Revue finale positions multiples** *(16 novembre 2026)* : équité et drawdowns
revalorisés avant achat, prix final rafraîchi après le portefeuille, étranglement
du risque cumulé, pannes/historiques isolés et risque affiché au stop corrigés.
981 tests Python, dont 65 PostgreSQL locaux, 32 Node, navigateur et golden validés.
Commit et push sur master demandés explicitement par Seb ; installation distincte.

✅ **Positions multiples PAPER — installation** *(16 novembre 2026)* : demande
explicite de Seb ; adapter surveillance, sorties, valorisation du portefeuille,
admission des achats et dashboard. Code vérifié, risque cumulé conservé ;
release multi-bougies incluant ce code installée après sudo, cinq places et
douze paires conservées. Premier cycle complet, aucune entrée admissible.
L’exercice de plusieurs positions simultanées sur cible reste à qualifier.

✅ **Diversification PAPER — recherche et diagnostic des entrées** *(16 novembre
2026)* : treize paires Kraken EUR contrôlées, cinq candidates documentées ;
aucun setup courant. Solde, révision et moteur vérifiés. Étude et faisabilité dans
`DIVERSIFICATION_PAPER.md` ; installation des cinq paires distincte, encore à faire.

✅ **R4 — comparatif macro H4 EMA50/100/200, laboratoire** *(16 novembre 2026)* :
72 scénarios exécutés sur 24 mois BTC/ETH/SOL, deux entrées/pentes/coûts ;
885 tests hors base et golden identique, défaut 200 conservé. À 80 pb tous
les scénarios perdent, aucun N≥100. Rapport, faux rebonds et lag dans
`BACKTEST.md`, D-095. La qualification économique R4 reste ouverte.

🟨 **Erreur réseau Kraken pendant un cycle** *(commencé le 12 novembre 2026)* :
correction et reprise PAPER sans exposition testées localement ; installation et
cycle de reprise sur la release systemd restent à vérifier.

🟨 **Supervision systemd PAPER du moteur** *(commencé le 12 novembre 2026)* :
service observé actif le 16 novembre à partir de 10:31 CET, cycle et heartbeat
confirmés. API et dashboard actifs. Veille longue et reprise après panne à qualifier.

🟨 **Disponibilité du modèle et reprise du moteur** *(commencé le 12 novembre 2026)* :
préparer le modèle avant une décision et vérifier les possibilités de supervision
PAPER sans modification du système ; qualification de panne et maintien à vérifier.

🟨 **Solde courant PAPER ajustable depuis le dashboard** *(commencé le 12 novembre 2026)* :
champ d’ajustement absolu, instantané financier `ADMIN_ADJUSTMENT`, historique
préservé, verrou financier et refus si une position est ouverte. Reste à vérifier
sur une base jetable et dans le WSL cible avant de déclarer la recette terminée.

🟨 **Reprise après connexion PostgreSQL idle fermée** *(commencé le 12 novembre 2026)* :
le moteur vérifie et rétablit sa connexion ledger pendant la veille H4, avec un
message périodique de vie. Test unitaire local réussi ; recette WSL après longue
veille et coupure réseau encore à faire. Un cycle PAPER complet a été observé
le 12 novembre, mais le processus lancé depuis cette session disparaît à la fin
de la commande de lancement ; maintien autonome non confirmé.

✅ **Revue dashboard v2 et mémoire PAPER** *(11 novembre 2026)* :
réponses incomplètes conservant le dernier affichage valide, timeouts de lecture,
ratios nets corrigés, plans incohérents exclus et pannes de cours isolées sans
publication de leçons. 921 tests Python dont 63 PostgreSQL, Chromium et golden
vérifiés ; D-094. Aucun changement des plafonds financiers ni des résultats clos.

✅ **Apprentissage PAPER automatique — code et recette locale** *(11 novembre 2026)* :
simulations prospectives, mémoire versionnée, worker horaire séparé, 20 résultats
puis 5 nouveaux et 24 h entre relectures, statut et historique dans le dashboard.
906 tests Python, 32 Node et Chromium vérifiés ; D-093.

✅ **Application Supabase de 0015** *(11 novembre 2026)* : autorisation explicite
reçue de Seb, fichier testé appliqué après contrôle des quatorze empreintes.
Quinze empreintes conformes, structure, rôle NOLOGIN, droits et RLS PAPER vérifiés.
Preuve : [vérification cible](audits/2026-11-11/learning-migration-verification.json).

🟨 **Installation du service de mémoire sur WSL** *(11 novembre 2026)* : préparer
le LOGIN privé membre de `tn_paper_learner` puis installer et démarrer le service.
La migration ne crée aucun LOGIN ni secret et n’active aucun processus.

✅ **Dashboard v2 — refonte intégrale de l’interface** *(11 novembre 2026)* :
nouvelle navigation en cinq espaces, identité graphite/vert, connexion et pilotage
refaits, graphiques adaptatifs et accessibles au clavier, export CSV borné et
conservation du dernier statut valide. Les 31 tests Node et la recette Chromium
sur API factice passent à 320/390/768/1440 px. Intégration avec la base cible à
qualifier : configuration SQL absente dans cet environnement. D-092.

🟨 **Interface — profils expliqués aux débutants** *(commencé le 11 novembre 2026)* :
explications des montants engagés et pertes prévues, exemple fictif en euros,
concentration nano, refus de minima et absence de preuve de rentabilité.
Explications livrées et vérifiées le 11 novembre avec Chromium, exemples
modifiables, glossaire et comparatif lisible sur mobile. Les limites économiques
et les prérequis du réel restent inchangés.

🟨 **R4 — profils petits/micro/nano budgets** *(commencé le 10 novembre 2026)* :
profils manuels PAPER, frais compris, limites de concentration explicites et
refus conservés sous les minima. Qualification mécanique à plusieurs budgets ;
aucune preuve de rentabilité déduite.
Lot vérifié le 11 novembre : 162 diagnostics, 878 tests dont 54 PostgreSQL et
sélection/enregistrement Chromium. Micro à 9,37 EUR finance les minima sur
l'instantané ; les rejeux micro/nano font deux pertes puis s'arrêtent. R4 reste
non validée. Guide : `docs/PROFILS_PETITS_BUDGETS.md`.

**R0 → R1 → R2 → R3 → R4 → R5 → R6 → R7.**

R3 et la préparation des mesures R4 peuvent avancer en parallèle après R2, mais
R5 exige la validation de toutes les étapes précédentes. Toute mise en réel reste
soumise à une autorisation explicite de Seb ; demander une roadmap ne l’autorise pas.

| Étape | Résultat à obtenir | État actuel |
|---|---|---|
| R0 | Une version candidate unique, intégrée et reproductible | Portage de sécurité intégré ; environnement qualifié et première CI réussie ; vérifier la CI de chaque candidat |
| R1 | Isolation PAPER et accès SQL fermés | Isolation PAPER corrigée et testée ; droits SQL cible fermés et vérifiés le 10 novembre |
| R2 | Exécution, risque et simulations fiables | Correctifs et contrats locaux livrés ; matrice complète multi-processus à qualifier |
| R3 | Déploiement PAPER supervisé et récupérable | Cible WSL retenue ; services, accès et exploitation à qualifier ; dump complet initial non bloquant selon décision de Seb |
| R4 | Politique économique qualifiée et taille d’ordre finançable | Bloqué : preuve hors calibration insuffisante |
| R5 | Recette PAPER de la version candidate sur la cible | À faire après R0–R4 |
| R6 | Canary réel explicitement autorisé et réconcilié | Non autorisé à ce stade |
| R7 | Exploitation réelle stabilisée, décision finale | Non commencée |

🟨 **R3 — fiabilisation des notifications** *(commencé le 10 novembre 2026)* :
file durable après SIGKILL et réessais après panne SQL/webhook vérifiés localement ;
conservation du volume et canal réel encore à qualifier sur la cible.

🟨 **R2 — budget prévu en LIVE** *(commencé le 10 novembre 2026)* : intégrer les
coûts et empêcher le relèvement automatique du risque pour financer le minimum.

🟨 **R4 — diagnostic public de faisabilité** *(commencé le 10 novembre 2026)* :
calculer un scénario frais compris, sans clé ni ordre, avec limites explicites.

🟨 **R3 — sonde externe du surveillant** *(commencé le 10 novembre 2026)* :
détecter sa disparition et les lectures SQL inconnues depuis un processus séparé.

🟨 **R3 — alertes durables et vie continue du moteur** *(commencé le 10 novembre 2026)* :
conserver les notifications après arrêt brutal, traiter les pannes SQL/webhook et
exiger une preuve de vie distincte des cycles H4/D1. Files durables et heartbeat
vérifiés localement ; API/sonde partagent le verdict, le navigateur expire sa
preuve. Le cycle est désormais contrôlé séparément avec un budget de trente
secondes ; ce budget et les délais bout en bout restent à qualifier sur la cible.
R3 n'est pas validée.

🟨 **R4 — couverture et mesure économique reproductible** *(commencé le 10 novembre 2026)* :
compléter l'historique public sans modifier les données financières, exporter un
jeu local vérifié et exécuter les scénarios gelés à frais défavorables. Distinguer
la mécanique de risque de la performance du LLM et conserver les refus.
876 bougies ajoutées et export de 137 767 lignes vérifié ; 77 bougies anciennes
restent absentes. La comparaison 2026 du prudent initial et du candidat autorisé
0,75 % / 30 % refuse tous les achats : 358 refus sur 1 882 cycles par scénario.
Ce diagnostic mécanique ne valide ni la faisabilité actuelle ni le LLM. Preuves :
`docs/audits/2026-11-10/ECONOMICS.md`.

🟨 **R3 — visibilité des livraisons en attente** *(commencé le 10 novembre 2026)* :
empêcher un état sain après résolution si l'alerte du surveillant attend encore
sa livraison. Indicateur partagé et acquittement conditionnel vérifiés localement ;
le canal réel et le déploiement restent à qualifier.

🟨 **R3/R4 — préparation opérationnelle complète** *(commencé le 10 novembre 2026)* :
produire un déploiement PAPER installable, une sauvegarde/restauration exécutable
et un protocole économique figé ; inventorier les dépendances et mesures réelles.
Le bundle et le protocole sont dans `deploy/` ; la recette locale de sauvegarde
optionnelle a réussi. Aucun service WSL n'est installé. Le compte contient 9,37 EUR,
frais taker privés 0,80 %/côté, et les trois paires restent refusées au diagnostic.

🟨 **R3 — délai de progression du cycle** *(commencé le 10 novembre 2026)* :
contrôle direct malgré un heartbeat actif, budget de trente secondes, échec
conservé pour les cycles annulés. Recette du WSL et du canal encore ouverte.

🟨 **R1/R3 — identités SQL PAPER séparées** *(commencé le 10 novembre 2026)* :
préparer et vérifier les groupes moteur/API, surveillant et sonde, sans mot de
passe dans une migration. Filtrage PAPER imposé en base, sonde en lecture seule
et surveillant limité aux observations et HALT. Application cible autorisée par Seb.
Migration 0014 appliquée et quatorze empreintes vérifiées sur trninja ; permissions
des quatre groupes contrôlées par SET ROLE. LOGIN privés et probes WSL restent à
effectuer. Aucun service n'est réputé installé par cette migration.

Responsabilité technique : préparation du code, migrations, tests, déploiement
PAPER et dossier de preuves. Responsabilité de Seb : validation du mandat de risque,
compte/budget, accès opérateur et décisions d’activation ou de poursuite. Les secrets
se configurent dans leur stockage prévu, jamais dans le chat ou le dépôt.

Chaque étape a un dossier daté avec commit, configuration expurgée, versions des
dépendances, schéma/checksums, commandes, résultats et anomalies. Elle ne devient
validée qu’après exécution des preuves. Une dérogation éventuelle doit être écrite
avant la mesure concernée ; aucun seuil n’est abaissé automatiquement après échec.

## R0 — Réunir et figer une seule version candidate

**Travail**

- Inventorier les correctifs non intégrés du checkout `work` et les porter
  sélectivement sur le master courant, avec conservation du capital et des dix briefs.
- Résoudre le conflit entre `0010_execution_safety.sql` local et
  `0010_capital_ledger.sql` publié. Ne pas écraser une migration appliquée : créer
  les migrations suivantes selon l’ordre réel de la base cible.
- Figer les dépendances d’exécution et le modèle/prompt/configuration retenus.
- Installer une CI obligatoire : Python, Node, PostgreSQL 17 neuf et migrations,
  golden sans bless automatique, contrôle navigateur et secrets.

**Passage** : clone neuf installé avec les versions figées ; mêmes résultats en CI
et local ; migrations depuis zéro et depuis une copie du schéma cible ; aucun
correctif nécessaire uniquement présent dans un checkout non publié. Tag ou commit
candidat unique. Les tests existants constituent une base, pas un quota suffisant.

## R1 — Fermer immédiatement les deux frontières de sécurité

**Travail**

- Rendre toute commande PAPER strictement locale : aucun create/cancel/withdraw
  exchange, y compris kill-switch, panic, réconciliation et scripts administratifs.
- Séparer les commandes : suspendre les achats, arrêter avec protections maintenues,
  liquider avec confirmation des fills. Une erreur ne doit pas retirer un stop
  sans traitement explicite de l’exposition restante.
- Révoquer EXECUTE hérité de PUBLIC sur les fonctions privilégiées, notamment
  `ensure_partitions(integer)` ; réserver la maintenance au rôle prévu, borner le
  paramètre, corriger les privilèges par défaut. Nouvelle migration uniquement.
- Vérifier tables, partitions, vues et fonctions : droits minimaux, RLS, vues
  `security_invoker` et absence de secrets exposés au client.

**Passage** : tests négatifs de tous les points d’entrée PAPER avec doubles de
mutation qui lèvent ; anon/authenticated refusés sur les fonctions privilégiées ;
advisors de sécurité relus et constats traités ou justifiés précisément. Validation
sur base jetable puis application contrôlée du durcissement sur cible. Aucun
ordre réel nécessaire pour cette preuve. Ferme A02 et A09 de l’audit.

## R2 — Qualifier les contrats financiers et la fidélité des outils

**Travail**

1. **Compte courant unique** : relire le solde exchange avant l’approbation finale,
   conserver réserves/cagnotte et recalculer valorisation/drawdowns cohérents.
   L’évaluation persistée est exactement celle envoyée ; aucune remontée de taille
   fondée sur un ancien snapshot SQL. Ferme A01.
2. **Fraîcheur** : préserver heure source, réception et décision ; vérifier ticker,
   dernière clôture attendue et continuité des séries. Donnée inconnue ou trop
   ancienne = refus d’entrée explicite. Ferme A08.
3. **Intentions durables** : persister identifiant stable et intention avant envoi ;
   gérer UNKNOWN par réconciliation, sans renvoi aveugle après timeout/redémarrage.
4. **Fills partiels** : cumuls dédupliqués, frais, quantité restante et ledger exacts ;
   après annulation, relire l’état final et protéger uniquement le reliquat confirmé.
   Aucun reliquat non protégé laissé sans traitement bloquant. Ferme A03/D01.
5. **Coordination commune** : moteur, panic, kill, reprise et rapprochement partagent
   un protocole de sérialisation. Définir le point d’autorisation d’un achat face
   à une suspension ; bloquer la reprise avec intention inconnue ou écart non résolu.
6. **Stops** : persister le nouvel ID après remplacement, vérifier sa couverture,
   réutiliser cet ID pour un second déplacement et vérifier les annulations ambiguës.
7. **Sonde de validation** : distinguer rejet confirmé et résultat inconnu. Un timeout
   ne vaut jamais succès ; aucune sonde ne doit envoyer un ordre réel en prétendant
   être une validation sans exécution. Ferme A07.
8. **Recherche/diagnostics** : conserver la raison des HALT dans le ledger mémoire,
   revalider l’âge des coûts au choix, compter les fills des ordres partiellement
   exécutés puis annulés et vérifier les contrats mémoire/SQL. Ferme A04/A05/A06/A10.

**Passage** : les dix contre-exemples de l’audit deviennent des tests imposant le
comportement corrigé. Ajouter une matrice de pannes : avant/après envoi, réponse
perdue, fill partiel, annulation ambiguë, arrêt brutal, commit échoué, perte du
verrou et concurrence moteur/urgence. Aucun double ordre ou débit, quantité ou
protection inventée ; UNKNOWN reste bloquant et récupérable. Suite complète,
SQL multi-connexions, golden et navigateur réussis, avec revue du diff financier.

## R3 — Préparer la cible et l’exploitation

**Travail**

- Conserver version, schéma, empreintes et paramètres expurgés de départ. Pour
  l'état initial sans ordre ni position, la sauvegarde complète est optionnelle
  et ne bloque pas le démarrage (décision de Seb du 10 novembre). L'outil de
  sauvegarde/restauration reste disponible pour l'exploitation ; rejouer toute
  migration nouvelle sur une base séparée avant application cible.
- Déployer la même version pour moteur, API, dashboard et surveillant ; identités
  et configuration appliquée visibles. Réconcilier les positions historiques.
- Installer les services avec redémarrage contrôlé. Avant chaque reprise, rapprocher
  les intentions ; ne pas relancer une mutation parce qu’un processus redémarre.
- Installer un surveillant indépendant : clé lecture seule distincte, contrôle des
  soldes/stops, HALT sans annulation, webhook testé et contrôle externe de sa vie.
- Exposer le dashboard uniquement via accès privé/TLS ; protéger sessions et TOTP.
  Préparer les clés dédiées de trading et d’urgence, sans retraits et avec restrictions
  IP applicables ; vérifier le comportement de nonce avec plusieurs processus.
- Mesurer quota/rétention des enregistrements. Définir sauvegarde, export, archivage
  et suppression contrôlée ; conserver les preuves financières non résolues.
- Écrire les procédures de stop absent, résultat inconnu, base/Ollama/réseau en panne,
  rotation de clé et retour à une version compatible du schéma.

**Passage** : checksums cible conformes et récupération qualifiée ; accès privés et
TOTP exercés ; redémarrages et pannes testés. Cible d’alerte proposée à qualifier :
incident critique détecté et notifié en **60 secondes maximum**, avec horodatages
source/réception. Surveillant ou moteur indisponible = état inconnu/alerte, jamais vert.
Le silence d’un webhook ne vaut pas absence d’incident.

## R4 — Figer le mandat et qualifier la stratégie

**Mandat proposé à valider avant les mesures finales**

Spot long, une position maximum, profil réellement supporté en LIVE ; capital
progressif et sélection de classement restent PAPER tant qu’ils n’ont pas leur
qualification propre. Risque prévu maximal proposé : **0,5 % de l’équité active par
trade, frais/glissement compris** ; limites journalière/hebdomadaire/depuis le plus
haut et budget de perte absolu sont fixés dans le dossier, sans seuil laissé implicite.
Aucune hausse automatique du capital, du risque ou de la fréquence.

Le budget de perte totale déjà documenté est **9,37 EUR**. Calculer la faisabilité
avec les minima/arrondis/frais Kraken actuels et le risque retenu. Si aucun ordre
sûr n’est finançable, le passage réel reste bloqué : aucun assouplissement automatique
pour fabriquer un canary. Tout changement de budget ou mandat relève d’une décision
explicite de Seb et impose une nouvelle vérification de faisabilité.

**Mesure**

- Figer stratégie, modèle/poids, prompt, leçons et hypothèses avant d’ouvrir la
  période finale hors calibration. Séparer clairement apprentissage et validation.
- Rejouer la politique entière, avec enveloppes, refus, frais, spread, glissement,
  minima et dates. Couvrir hausse, baisse et marché latéral ; comparer cash et
  buy & hold sur le même univers et les mêmes dates.
- Obtenir **au moins 100 trades clos simulés** sur le protocole préenregistré,
  avec résultats de la période hors calibration séparés. Ne pas additionner des
  variantes corrélées pour gonfler artificiellement l’effectif.
- Exiger espérance nette positive et drawdown maximal inférieur au plafond déclaré,
  y compris sous coûts défavorables documentés. Examiner l’incertitude par blocs
  temporels et la concentration des gains ; un intervalle compatible avec une
  perte importante maintient un verdict économique insuffisant.

**Passage** : rapport reproductible, données/configurations/versions archivées,
critères chiffrés atteints hors calibration et faisabilité du compte cible démontrée.
Les 100 trades sont un minimum de mesure, pas une garantie statistique. Zéro trade,
une courte fenêtre gagnante ou un golden identique ne suffisent pas. Toute retouche
après examen de la validation consomme cette période et exige une nouvelle validation.

## R5 — Recette PAPER sur la cible, version gelée

**Durée minimale proposée : 14 jours consécutifs ET 20 cycles programmés** ; la
cadence D1 peut donc imposer plus de 14 jours. Cette durée valide l’exploitation,
pas à elle seule les 100 trades ou la rentabilité de R4.

**Travail** : tourner avec données réelles, modèle prévu, code et règles candidats,
enveloppes propres et aucun ordre réel. Exercer suspension pendant inférence,
réautorisation TOTP, changement de réglages, redémarrage, indisponibilité réseau/SQL/
LLM, surveillance et export/rejeu. Les urgences restent testables sans argent réel.

**Passage** : tous les cycles attendus sont expliqués ; données/révisions effectives
visibles ; aucun incident financier ou de sécurité non résolu ; alertes reçues dans
le délai qualifié ; états rapprochables après panne. Les écarts de coût et les refus
sont présentés sans forcer les achats. Une correction touchant les contrats financiers
rouvre R2 et la recette concernée ; la fenêtre stable ne couvre pas un mélange de versions.

## R6 — Canary réel sous autorisation explicite

**Prérequis** : R0–R5 validées ; sous-compte dédié sans avoir manuel ; clé vérifiée,
restrictions et retraits bloqués ; budget/règles approuvés ; opérateur disponible et
procédure d’urgence prête. Kraken spot n’offre pas le testnet supposé par certains
anciens documents : ce canary engage bien de l’argent réel.

**Parcours** : autoriser explicitement les verrous live pour la version et le compte
retenus ; rapprochement propre ; effectuer **au moins trois allers-retours de taille
minimale compatible avec le mandat**, sans dépasser le budget global accepté.
Couvrir entrée avec stop visible, sortie normale, sortie par stop et récupération
après redémarrage d’un processus sous supervision. Ne jamais retirer la protection
pour fabriquer une panne ; les cas dangereux se qualifient par injection en R2.

**Passage** : pour chaque ordre, intention, ID exchange, quantité/frais/fills et
position du ledger concordent aux précisions du marché ; aucune exécution inconnue,
position non suivie ou protection absente non traitée. Les écarts de coût restent
dans les hypothèses qualifiées. Aucun critère ne peut être remplacé par « pas d’erreur
apparente ». Seb valide explicitement la poursuite.

## R7 — Stabilisation réelle et go live définitif

**Durée minimale proposée : 30 jours consécutifs** au budget canary approuvé et
**10 trades clos réels minimum**. Si la stratégie trade peu, prolonger la période ;
ne pas augmenter la fréquence pour atteindre un compteur. Cet effectif valide
principalement l’exécution et les coûts, pas une nouvelle preuve de rentabilité.

Revue quotidienne initiale : rapprochement compte/ledger, stops, intentions,
limites de risque, réserve, frais, logs et alertes. Aucune promotion de stratégie
ou augmentation de budget pendant cette qualification.

**Go live définitif** seulement si :

- R0–R6 sont prouvées sur la version exploitée et leurs preuves sont archivées ;
- aucun incident critique ni résultat UNKNOWN ne reste ouvert ;
- rapprochement quotidien sans écart inexpliqué ; respect du mandat et du budget ;
- coûts observés compatibles avec le protocole économique ; aucun signal nouveau
  invalidant cette qualification, sinon retour à R4 ;
- récupération, alertes et procédures d’urgence ont été exercées ; la sauvegarde
  complète de la base initiale n'est pas une porte bloquante ;
- Seb approuve la fiche finale : commit, schéma, compte, budget, plafonds, procédures,
  responsable des alertes et date de revue suivante.

Le go live définitif signifie autorisation d’exploitation durable **dans ce mandat
et ce budget**. Toute augmentation de capital ou changement stratégique est une
nouvelle décision, avec analyse d’impact et requalification proportionnée.

## Arrêt, récupération et changements de version

Résultat d’ordre inconnu, quantité divergente, données périmées, limite franchie
ou perte de surveillance : interdire les nouvelles entrées, conserver les stops,
rapprocher les faits et notifier. Une exposition non protégée relève de la procédure
d’urgence qualifiée ; ne pas attendre la prochaine clôture H4/D1. Une perte de
connexion ne doit jamais déclencher une vente ou annulation aveugle.

Pas de reprise automatique d’un incident financier non résolu. Retour logiciel
seulement après vérification de compatibilité du schéma et des intentions en vol ;
aucune restauration aveugle de base pendant qu’un compte exchange évolue.

**Planification** : R0–R3 sont un chantier logiciel/infrastructure estimable après
inventaire du portage. R4 dépend de l’historique et du résultat ; R5/R7 comportent
des durées minimales et R6 dépend des occasions finançables. Il n’existe pas de date
honnête de go live définitif tant que la stratégie et le budget n’ont pas passé R4.
Les durées et effectifs proposés ici constituent le protocole par défaut à valider
avant activation, et non des preuves déjà obtenues.


<a id="ameliorations"></a>

## Améliorations après le socle de sécurité

Ces travaux ne remplacent aucune porte R0–R7. Les fonctionnalités I-01 à I-10
sont livrées en première version ; leur utilisation est décrite dans
[OBSERVATION_ET_RECHERCHE.md](OBSERVATION_ET_RECHERCHE.md). Le tableau conserve
les preuves à obtenir, sans maintenir les anciens briefs d’implémentation.

| Brief | Version livrée | Qualification restante |
|---|---|---|
| I-01 | Classement `lexicographic-v1`, observation par défaut, sélection PAPER explicite et revalidation finale | Comparaison hors échantillon avant toute décision de déploiement |
| I-02 | Diagnostics de positions/fills partiels et rapports H4/swing/meanrev, couverture explicite | Historique complet à accumuler ; aucun extrême intrabougie prétendu |
| I-03 | Capture typée, artefacts dédupliqués, rejeu du véritable runtime sans I/O réelle | Rétention, charge et reprise d’un processus interrompu à qualifier en exploitation |
| I-04 | Suspension persistante des achats, révision, TOTP à la réautorisation | Recette administrative sur le déploiement cible |
| I-05 | Jusqu’à trois portefeuilles indépendants, données causales, actions mécaniques/enregistrées | Données multi-années, actions LLM figées, contrôle hors calibration |
| I-06 | Coût de profondeur daté, spread/impact/frais et cas inconnus | Mesure du carnet réel et confrontation aux fills |
| I-07 | Politique immuable par position, versions demandées/appliquées, adoption historique PAPER explicite | Recette de migration des anciennes positions et de changement de profil |
| I-08 | Parcours complet avant/après LLM, opportunités/tentatives/achats séparés | Observation continue et rétention à dimensionner |
| I-09 | Processus indépendant, clé lecture seule, incidents, fraîcheur, webhook, commandes HALT uniquement | Installer le processus, son canal réel et une sonde externe de disponibilité |
| I-10 | Cohortes poids/prompt/leçons/politique, effectifs et biais de sélection | Accumuler des labels clos ; aucune modification automatique du seuil |

### Besoins produit non réalisés

| ID / origine | Brief technique | Validation attendue |
|---|---|---|
| C-01 / F-01 | Compléter les parcours I-08 avec une cause dominante lisible : financement, minima, coûts, absence de setup ou incident. Réutiliser décisions et opportunités persistées ; aucun conseil automatique d’apport ou de hausse du risque. | Distinguer clairement une attente stratégique, un budget insuffisant et une panne sur scénarios figés. |
| C-02 / F-02 | Exposer le montant manquant dans la cagnotte et les motifs de palier bloqué : pertes non récupérées, clôture non gagnante, délai, plafond actif ou promotion déjà consommée. Calculer depuis le contrôleur de capital, sans dupliquer ses règles dans le navigateur. | Une date seule ne promet pas de promotion ; montants, cadence et plafonds correspondent au ledger. |
| C-03 / F-03 | Afficher les événements de `capital_events` liés à chaque clôture : PnL net, réserve, cagnotte et promotion active. Lectures privées par mode, pagination bornée et liens vers les diagnostics. | Reconstruire les soldes depuis la référence ; aucun transfert interne compté comme bénéfice. |
| C-04 / F-04 | Séparer PnL brut et estimation nette après frais/glissement de sortie ; calculer le seuil de rentabilité avec le modèle de coûts du moteur. Afficher hypothèses, date et état inconnu si le prix manque. | Un mouvement brut positif encore déficitaire après coûts n’est jamais étiqueté gain net. |
| C-05 / F-05 | Préserver le dernier statut valide pendant une panne, valider les événements SSE avant rendu, conserver leur date source et empêcher le chevauchement des rafraîchissements. Le quota UNKNOWN est déjà livré ; la robustesse générale du flux reste à qualifier. | Tester coupure, erreur 500, événement invalide, réponses hors ordre et reconnexion sans rafraîchir artificiellement les données. |
| C-06 / F-06 | Ajouter un aperçu guidé de réconciliation PAPER : écarts, effets sur les enveloppes, confirmation et journal de correction. Réutiliser le plan de réconciliation et les transactions existants ; ne pas purger les historiques. | Une correction ne devient ni apport ni bénéfice fictif ; mode PAPER visible, refus de l’application d’un aperçu devenu périmé. |
| C-07 / B-02 | Relire chaque handler API conservant la configuration de démarrage et préciser les champs courants, demandés et appliqués. Réutiliser les révisions CAS et la politique immuable déjà livrées. | Après modification concurrente, statut, prévisualisation et décision persistée réfèrent aux bonnes versions ; incompatibilités signalées sans faux succès. |

La validation cible la conservation des montants, les conflits de révision et
les erreurs d’I/O, complétée par la recette du rendu. Aucun diagnostic ne crée
une commande financière supplémentaire.

## Dernière livraison documentaire

- ✅ **Lot 9 — Réduction des points d’entrée** *(2026-11-10)* : README à trois
  liens, suppression des six documents redondants après fusion de leur contenu
  utile. Liens et contrôle global vérifiés, publication sur master.
