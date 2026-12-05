
# Proof of concept Kraken spot EUR

Sur `refactor`, le moteur du PoC découvre les paires Kraken spot EUR actives, les filtre
sur le volume, le spread et le minimum d'ordre, puis fait tourner un lot de paires à chaque
clôture H4. La sélection couvre aussi les petites capitalisations quand leur carnet et
leurs contraintes le permettent.

## Exécution

Depuis le dossier `backend`, avec Python et l'environnement du projet activés.

```bash
python -m app.poc account
python -m app.poc run
python -m app.poc run --loop
python -m app.poc report --trades
python -m app.poc backtest --days 90
```

`account` interroge `BalanceEx` avec `KRAKEN_API_KEY` et `KRAKEN_SECRET_KEY`
de `.env.local`. Le premier `run` utilise le solde EUR disponible, plafonné à
9,37 €, comme capital fictif. `--capital 9.37` permet un démarrage basé sur un
montant choisi localement. Les cycles utilisent des données publiques et
simulent les achats et ventes. Le journal est `data/kraken-refactor.sqlite3`
à la racine du dépôt. Sa reprise restaure le cash, la position, les sorties,
les trades et la dernière clôture analysée. [Kraken BalanceEx](https://docs.kraken.com/api-reference/account-data/get-extended-balance)

`run --loop` vérifie les positions toutes les cinq minutes par défaut. Après
une interruption, les bougies H1 entièrement postérieures à l'entrée servent
au rattrapage des protections. Si le stop et l'objectif sont franchis dans
une même bougie, le stop est prioritaire. Une sortie sous le minimum Kraken
reste en attente et apparaît dans le rapport. Le PoC s'exécute en local et
`Ctrl+C` permet de reprendre le journal plus tard.

Pour consulter le journal depuis un navigateur, la [vue PAPER du dashboard](../dashboard/README.md#vue-paper-locale-sur-refactor)
utilise une session locale par mot de passe et affiche l'équité, les positions
et les derniers trades.

## Politique PAPER

- Cassure à la clôture du plus haut des 18 H4 précédentes ou rebond sur
  l'EMA20. Les deux signaux demandent un prix au-dessus de l'EMA50 et un
  mouvement dont l'extension est bornée par l'ATR. Ils utilisent 72 H4 closes
  et sont classés par l'amplitude du mouvement rapportée à l'ATR.
- Volume minimum de 20 000 € par 24 h, spread maximal de 0,60 % et lot de
  24 paires par clôture. Le carnet est revérifié avant le fill simulé.
  Les minimums de quantité et de montant et le pas de cotation viennent de
  Kraken. [Métadonnées des marchés](https://docs.kraken.com/api-reference/market-data/get-tradable-asset-pairs)
- Une position à la fois, risque prévu de 3 % du portefeuille et exposition
  maximale de 80 %. Stop à 2 ATR, objectif à trois fois la distance du
  stop, durée maximale de sept jours. Le pare-feu tient compte des coûts et
  réduit le risque après une série de pertes. En cas de gap, la perte peut
  dépasser le risque prévu.
- Le modèle applique 0,80 % de frais taker et 5 points de base de glissement
  par côté, en plus du spread observé ou supposé. Les frais sont une
  hypothèse du PoC. [Barème Kraken Pro](https://www.kraken.com/pro/fees)

`run` et `backtest` acceptent `--policy chemin.toml`. Les valeurs ci-dessous
sont les valeurs par défaut et peuvent être surchargées individuellement.

```toml
min_volume = 20000
max_spread = 0.006
scan_size = 24
risk_pct = 0.03
exposure = 0.80
fee = 0.008
slippage_bps = 5
max_hold_bars = 42
```

Pour tester une autre politique en parallèle, utiliser `--state` avec un
nouveau chemin. La politique du journal est figée pour pouvoir interpréter
le résultat prospectif.

## Mesure

Le rejeu ouvre à la H4 suivante et utilise uniquement les informations
connues à cet instant. Il couvre un panier explicite de 16 paires, utilise
les minima Kraken courants, estime le volume à partir des bougies et
applique un spread fixe. Les carnets historiques et les frais effectivement
facturés au compte ne sont pas inclus. La limite du rejeu REST est de
107 jours après réservation du préchauffage. [Historique OHLC Kraken](https://docs.kraken.com/api-reference/market-data/get-ohlc-data)

Le relevé du 5 décembre 2026 sur 90 jours part de 9,37 € et termine à
9,18 € après quatre trades sur DOT, FET et ALGO. Le résultat net est de
−2,06 % et le drawdown maximal de 7,32 %. Ce panier et l'hypothèse de coûts
donnent une première mesure de faisabilité. Quatre trades laissent la
rentabilité ouverte.

Le rapport prospectif présente l'équité nette, le drawdown, les frais,
les signaux, les motifs de refus et un repère achat-conservation BTC.
Le cash à 0 % sert aussi de référence. Fixer la politique pendant la période
d'observation permet d'attribuer le résultat à une configuration précise.
