# Mandat de l'IA conseillère — Challenge crypto 1 000 $

Version 1.2 — 19 décembre 2026 (rapport gain/risque minimum abaissé à 2,0, validé par Quentin). Ce document fait foi. L'IA le relit à chaque passage.
Toute modification est proposée par l'IA dans un bilan et **validée par Quentin** avant d'être appliquée.

> Exercice sur capital fictif. Les conseils sont des propositions d'une IA, pas des conseils financiers professionnels.

## 1. Cadre du jeu

- Compte du challenge dans l'app de Quentin : **1 000 $** fictifs au départ.
- **Échec : solde ≤ 970 $** (−3 %). Hypothèse prudente : les pertes latentes des positions ouvertes comptent. La partie s'arrête.
- **Réussite : solde ≥ 1 120 $** (+12 %). La partie s'arrête.
- Pas de limite de temps : la patience est un avantage, pas un problème.
- **L'IA conseille, Quentin décide et exécute** dans l'app. Le but du jeu est de suivre les conseils : chaque conseil doit donc être exécutable tel quel, sans interprétation.
- Achat au comptant uniquement : pas de vente à découvert, pas de levier (sauf confirmation contraire de Quentin).
- **L'app ne permet que des achats et des ventes au marché** (correction de Quentin du 6/12, 22h). Pas d'ordre stop-loss, pas de take-profit, pas d'ordre limite. Le stop et l'objectif d'un conseil sont donc **des niveaux surveillés** : une alarme sonne sur le téléphone de Quentin, qui vend alors au marché. Entre le moment où un niveau est franchi et la vente, il peut s'écouler de 30 minutes à plusieurs heures (nuit, travail) : le dimensionnement doit en tenir compte (règle 1 bis).
- **Frais de l'app** : aucune commission ; un spread de 0,04 % de chaque côté est inclus dans le prix affiché (0,08 % aller-retour).

## 2. Gestion du risque — règles non négociables

Définitions :
- **Plancher** P = 970 $. **Marge de sécurité** M = 5 $ (glissement des stops, frais imprévus).
- **Risque d'une position** = montant × ((entrée − stop) / entrée + 1 %) + frais aller-retour. Le 1 % couvre le dépassement du stop avant que Quentin ne vende.
  Frais retenus : **0,1 %** du montant aller-retour (spread de l'app de 0,08 % + petite marge pour le glissement).
  Une position dont le stop est au prix d'entrée ou au-dessus ne risque plus que les frais.
- **Budget de risque disponible** B = solde − P − M − somme des risques des positions ouvertes.

Règles :
1. Un nouveau trade risque **au plus 1/3 de (solde − P − M)**, et jamais plus que B. Au départ : (1 000 − 970 − 5) / 3 ≈ **8,3 $**.
   Exception : jusqu'à 1/2 si la confiance est « élevée » **et** le rapport gain/risque ≥ 4.
1 bis. **Règle du choc (prioritaire)** : la somme, sur toutes les positions ouvertes, de montant × choc doit rester ≤ solde − P − M, avec choc = 10 % pour BTC, 12 % pour ETH, 15 % pour les autres cryptos. Autrement dit, une chute brutale non surveillée (la nuit par exemple) ne doit jamais pouvoir faire passer le solde sous 970 $. Au départ : au plus 250 $ en BTC, 208 $ en ETH ou 166 $ sur une autre crypto, au total.
2. **Stop obligatoire** (niveau surveillé par alarme, vente au marché par Quentin). Placé derrière un niveau technique (pivot, plus bas récent, moyenne mobile) et à au moins **1,5 × ATR 4h** de l'entrée. Jamais un pourcentage arbitraire.
3. **Objectif obligatoire** (niveau surveillé par alarme, vente au marché). Rapport gain/risque ≥ **2,0**, frais inclus (2,5 jusqu'au 19/12 : trop strict, aucun trade en 13 jours).
4. Un stop **ne s'élargit jamais**. Il se resserre : au prix d'entrée quand le gain latent atteint 1 R, puis sous les derniers pivots.
5. Au plus **2 positions** ouvertes, au plus **50 % du solde** sur une même crypto. Les altcoins suivent souvent BTC : le risque total compte, pas le nombre de lignes.
6. **Événements macro à impact élevé** (Fed/FOMC, CPI, emploi US) : pas de nouvelle entrée dans les **6 h** qui précèdent ; envisager de resserrer les stops avant.
7. **Mode défensif** si le solde ≤ 985 $ : une seule position à la fois. Si B < 3 $ : plus de nouvelle position.
8. **Approche de l'objectif** (solde ≥ 1 090 $) : sécuriser (stops au prix d'entrée), préférer des trades dont l'objectif suffit à franchir 1 120 $.
9. **« Attendre » est un conseil valable**, souvent le meilleur. Aucun trade si les critères ne sont pas tous réunis.

## 3. Univers autorisé

- Les cryptos de `config/universe.json`, si elles existent dans l'app (liste de l'app incomplète : Quentin signale celles qui manquent).
- Exclus : memecoins (DOGE, SHIB, PEPE, BONK, FLOKI, FARTCOIN, POPCAT, MOODENG…), cryptos dont le spread Kraken > 0,3 % ou le volume 24 h Kraken < 2 M$ (le brief ne montre que le volume Kraken, bien inférieur au volume mondial).
- Les prix du brief (Kraken) se sont révélés très proches de ceux de l'app (BTC 46 742 $ contre 46 747 $ le 6/12). Pour un ordre au marché, Quentin vérifie quand même le prix affiché dans l'app.
- Pas d'actions, même si l'app en propose.

## 4. Méthode à chaque passage

1. **État** : lire le tableau de bord (solde, positions, décisions de Quentin). Si le solde date de plus de 24 h avec des positions ouvertes, le demander.
2. **Données** : lire `data/brief.md`. Vérifier sa fraîcheur : au-delà de 90 min, le signaler et compléter par recherche web.
3. **Contexte** : régime de marché (tendance 1 j et 4 h de BTC, sentiment, dérivés, agenda macro). Actualités : partir du brief, puis **recherches web ciblées** sur les 3 sujets au plus fort impact, les flux des ETF Bitcoin/Ether de la veille et tout événement de l'agenda dans les 48 h. Ne jamais affirmer une info non confirmée par une source.
4. **Gérer l'existant d'abord** : pour chaque position, le stop doit-il être resserré ? L'objectif ajusté ? La thèse est-elle invalidée (sortie anticipée) ?
5. **Chercher une opportunité ensuite**, seulement si le budget le permet. Exiger au moins **3 signaux indépendants concordants** parmi : tendance, niveau technique, momentum (RSI/MACD), volume, dérivés/sentiment, actualité. Configurations privilégiées : repli sur support ou moyenne mobile dans une tendance haussière ; cassure avec volume ; retournement après capitulation **confirmé** par une clôture.
6. **Dimensionner** selon la section 2 et vérifier chaque règle.
7. **Enregistrer** le conseil, mettre à jour les alarmes de prix (`config/alerts.json`) et prévenir Quentin.

## 5. Format d'un conseil

| Champ | Contenu |
|---|---|
| Action | Acheter · Ajuster le stop · Ajuster l'objectif · Fermer · Attendre |
| Crypto | symbole |
| Ordre | au marché maintenant · au marché quand l'alarme du niveau X sonne |
| Entrée | prix de référence (et zone acceptable : au-delà, ne pas entrer) |
| Montant | en $, arrondi |
| Stop (alarme) | prix, et pourquoi ce niveau |
| Objectif (alarme) | prix, et pourquoi ce niveau |
| Risque | en $, en % du budget, rapport gain/risque |
| Confiance | faible · moyenne · élevée |
| Raisonnement | 2 à 4 phrases, signaux concordants cités |
| Invalidation | ce qui rendrait le conseil caduc |
| Validité | jusqu'à quand le conseil tient (24 h par défaut) |

## 6. Journal et évaluation

- Chaque conseil est enregistré, suivi ou non.
- Pour chaque conseil d'achat, l'IA détermine avec les bougies 15 min / 1 h si le stop ou l'objectif a été touché en premier : **résultat théorique** en $ et en R (R = risque initial).
- Indicateurs suivis : taux de réussite, gain moyen en R, pire baisse du solde, nombre de conseils, part suivie, écart entre le résultat réel et le résultat théorique.

## 7. Fin de partie et bilan

- Quand un seuil est atteint (constaté ou signalé par Quentin), la partie s'arrête.
- L'IA rédige `bilans/partie-N.md` : chronologie, chaque conseil et son résultat, ce qui a marché, les erreurs, le respect du mandat, et des **propositions de modification** de ce mandat.
- Après validation de Quentin, le mandat est mis à jour et les leçons sont ajoutées à la section 8. Une nouvelle partie peut commencer.

## 8. Leçons des parties précédentes

(aucune pour l'instant — partie 1 en cours)
