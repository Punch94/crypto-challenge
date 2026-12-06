# Challenge crypto — IA conseillère

Une IA (Claude) conseille Quentin sur un challenge crypto de 1 000 $ fictifs (échec à 970 $, réussite à 1 120 $). Quentin décide et exécute dans son app.

## Fonctionnement

| Couche | Où | Quand | Rôle |
|---|---|---|---|
| Collecteur | GitHub Actions (`collector/`) | toutes les 30 min, 24 h/24 | Prix, bougies 1h/4h/1j, indicateurs (EMA, RSI, MACD, ATR, volumes, pivots), dérivés (funding, open interest), Fear & Greed, dominance, agenda macro, actualités (15 flux) → `data/` |
| Veille des alarmes | GitHub Actions (`collector/veille.py`) | toutes les 5 min (souvent 5 à 15 min en réalité) | Bougies 1 min Kraken : notification ntfy si un niveau de `config/alerts.json` est touché ou approché |
| Alertes de marché | collecteur complet | toutes les 30 min | Mouvement brutal (±4 % en 1h, ±7 % en 4h), info urgente, alarmes en secours |
| Cerveau | tâches planifiées Claude | 7h47, 12h47, 18h47, 22h47 (Bruxelles) | Lit `MANDAT.md`, `data/brief.md`, le tableau de bord ; conseille ; met à jour les alarmes |
| Journal | tableau de bord (artifact Claude) | à la demande | Décisions de Quentin, solde, positions, historique des conseils |

## Fichiers

- `MANDAT.md` — les règles de l'IA (source de vérité).
- `config/universe.json` — cryptos suivies · `config/news_sources.json` — flux d'actualité · `config/alerts.json` — niveaux surveillés (écrit par l'IA) · `config/ntfy.json` — canal de notification.
- `data/brief.md` — résumé lisible du dernier passage · `data/latest.json`, `data/news.json`, `data/calendar.json`, `data/candles/*.json` — données détaillées.
- `bilans/` — bilans de fin de partie.

## Notifications

App **ntfy** sur le téléphone, abonnée au canal dont le nom est stocké dans le secret GitHub `NTFY_TOPIC` (jamais écrit dans ce dépôt public).
