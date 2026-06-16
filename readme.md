# Budgette — « Le Grand Livre »

Application de gestion de budget personnel (Flask + SQLite + Chart.js), habillée
d'une direction artistique de registre comptable français : papier crème, encre
vert-noir, vermillon comptable, titres en **Fraunces** italique et chiffres en
**Spline Sans Mono**.

## Lancer avec Docker (recommandé)

```bash
docker compose up -d      # construit l'image et démarre sur http://localhost:5001
docker compose down       # arrête et supprime le conteneur (les données persistent)
```

- **Compte démo** : `demo@budgette.fr` / `demo` (seedé au premier démarrage).
- La base SQLite vit dans le volume nommé `budgette-data` : elle survit aux
  `down` / `up`. Pour repartir de zéro : `docker compose down -v`.
- Variables d'environnement (optionnelles) :
  - `SECRET_KEY` — clé de session Flask (`SECRET_KEY=xxx docker compose up -d`).
  - `SEED_DEMO` — `0` pour démarrer sans le compte démo (défaut `1`).

## Lancer en local (sans Docker)

```bash
./run.sh                  # crée le venv, initialise + seed la base, démarre sur le port 5001
```

## Fonctionnalités

- **Tableau de bord** — solde en temps réel, dépenses journalières, répartition par catégorie.
- **Transactions** — écritures dépenses/revenus avec filtres mois/catégorie/type.
- **Projections** — moyenne mensuelle, projection fin de mois, tendances par catégorie.
- **Simulation** — calcul d'impact d'opérations « au brouillon », sans toucher au registre.
- **Mode visiteur** — essai sans compte, données en session uniquement.
- **Jour / Nuit** — papier clair ou encre sombre.


https://budgette-ye2b.onrender.com/
