# Mandat de l'IA conseillère — Challenge crypto 1 000 $

Version 1.6 — 31 décembre 2026 (préalable de capture levé : shorts crypto autorisés, validé par Quentin). Version 1.5 du 31/12 (grandes actions autorisées à l'achat). Version 1.4 du 31/12 (shorts autorisés sans levier). Version 1.3 du 25/12 (stop loss et take profit automatiques de l'app, règle du choc et dépassement du stop allégés, validé par Quentin). Version 1.2 du 19/12 : rapport gain/risque minimum abaissé à 2,0. Ce document fait foi. L'IA le relit à chaque passage.
Toute modification est proposée par l'IA dans un bilan et **validée par Quentin** avant d'être appliquée.

> Exercice sur capital fictif. Les conseils sont des propositions d'une IA, pas des conseils financiers professionnels.

## 1. Cadre du jeu

- Compte du challenge dans l'app de Quentin : **1 000 $** fictifs au départ.
- **Échec : solde ≤ 970 $** (−3 %). Hypothèse prudente : les pertes latentes des positions ouvertes comptent. La partie s'arrête.
- **Réussite : solde ≥ 1 120 $** (+12 %). La partie s'arrête.
- Pas de limite de temps : la patience est un avantage, pas un problème.
- **L'IA conseille, Quentin décide et exécute** dans l'app. Le but du jeu est de suivre les conseils : chaque conseil doit donc être exécutable tel quel, sans interprétation.
- **Longs et shorts autorisés, sans levier** (confirmation de Quentin du 31/12 ; achats uniquement jusque-là). Règles propres aux shorts : section 2 bis.
- **Ordres de l'app** (correction de Quentin du 25/12, qui remplace celle du 6/12 et toute consigne disant que l'app n'a ni stop-loss ni take-profit) : achats et ventes au marché, plus un **stop loss** et un **take profit automatiques** (« Clôture automatique ») réglés sur chaque position. Ils ferment la position tout seuls, même téléphone éteint ou app fermée. Limite : **le stop loss ne peut pas être placé au-dessus du prix d'entrée**. Pas d'ordre limite d'entrée connu : une entrée sur un niveau reste une alarme suivie d'un achat au marché.
- Conséquences : le stop initial et l'objectif de chaque conseil sont **réglés dans l'app** au moment de l'achat. Un stop remonté **au-dessus du prix d'entrée** ne peut être qu'un **niveau surveillé** (alarme ntfy, vente au marché par Quentin, de 30 minutes à plusieurs heures de délai) ; le stop loss de l'app reste alors au prix d'entrée comme filet de sécurité. Les alarmes ntfy servent aussi à vérifier qu'une position s'est bien fermée.
- **Frais de l'app** : aucune commission ; un spread de 0,04 % de chaque côté est inclus dans le prix affiché (0,08 % aller-retour).

## 2. Gestion du risque — règles non négociables

Définitions :
- **Plancher** P = 970 $. **Marge de sécurité** M = 5 $ (glissement des stops, frais imprévus).
- **Risque d'une position** = montant × ((entrée − stop) / entrée + 0,3 %) + frais aller-retour. Le 0,3 % couvre le glissement du stop loss automatique (1 % jusqu'au 25/12, quand le stop dépendait de la réaction de Quentin).
  Frais retenus : **0,1 %** du montant aller-retour (spread de l'app de 0,08 % + petite marge pour le glissement).
  Une position dont le stop loss de l'app est au prix d'entrée ne risque plus que les frais.
- **Budget de risque disponible** B = solde − P − M − somme des risques des positions ouvertes.

Règles :
1. Un nouveau trade risque **au plus 1/3 de (solde − P − M)**, et jamais plus que B. Au départ : (1 000 − 970 − 5) / 3 ≈ **8,3 $**.
   Exception : jusqu'à 1/2 si la confiance est « élevée » **et** le rapport gain/risque ≥ 4.
1 bis. **Règle du choc (prioritaire)** : la somme, sur toutes les positions ouvertes, de montant × choc doit rester ≤ solde − P − M, avec choc = 5 % pour BTC, 6 % pour ETH, 8 % pour les autres cryptos (10 / 12 / 15 % jusqu'au 25/12, sans stop automatique). Elle couvre un krach éclair où le stop loss automatique serait exécuté bien plus bas que son niveau : même alors, le solde ne doit jamais pouvoir passer sous 970 $. Au départ : au plus 500 $ en BTC, 416 $ en ETH ou 312 $ sur une autre crypto, au total (et la règle 5 limite à 50 % du solde par crypto).
2. **Stop obligatoire**, réglé comme stop loss dans l'app dès l'achat (et doublé d'une alarme de contrôle). Placé derrière un niveau technique (pivot, plus bas récent, moyenne mobile) et à au moins **1,5 × ATR 4h** de l'entrée. Jamais un pourcentage arbitraire.
3. **Objectif obligatoire**, réglé comme take profit dans l'app dès l'achat. Rapport gain/risque ≥ **2,0**, frais inclus (2,5 jusqu'au 19/12 : trop strict, aucun trade en 13 jours).
4. Un stop **ne s'élargit jamais**. Il se resserre : au prix d'entrée quand le gain latent atteint 1 R (dans l'app), puis sous les derniers pivots (niveau surveillé par alarme, l'app refusant un stop au-dessus de l'entrée).
5. Au plus **2 positions** ouvertes, au plus **50 % du solde** sur une même crypto. Les altcoins suivent souvent BTC : le risque total compte, pas le nombre de lignes.
6. **Événements macro à impact élevé** (Fed/FOMC, CPI, emploi US) : pas de nouvelle entrée dans les **6 h** qui précèdent ; envisager de resserrer les stops avant.
7. **Mode défensif** si le solde ≤ 985 $ : une seule position à la fois. Si B < 3 $ : plus de nouvelle position.
8. **Approche de l'objectif** (solde ≥ 1 090 $) : sécuriser (stops au prix d'entrée), préférer des trades dont l'objectif suffit à franchir 1 120 $.
9. **« Attendre » est un conseil valable**, souvent le meilleur. Aucun trade si les critères ne sont pas tous réunis.

## 2 bis. Règles propres aux shorts

Un short gagne quand le prix baisse et perd quand il monte. Toutes les règles de la section 2 s'appliquent, en miroir :
- **App** (réponses de Quentin du 31/12) : stop loss automatique comme pour un long, aucun frais de maintien, pas de levier par défaut. Un levier facultatif existe : **ne jamais l'activer**, et le rappeler dans chaque conseil de short.
- **Premier short** : demander à Quentin une capture juste après l'ouverture, pour vérifier le stop loss, le take profit et l'absence de levier. Si le stop loss ne peut pas être réglé, clôturer aussitôt.
- **Mêmes exigences que pour un achat** : 3 signaux indépendants concordants, rapport gain/risque ≥ 2,0, au plus 1/3 de (solde − P − M) par trade.
- **Stop loss automatique obligatoire au-dessus de l'entrée**, derrière une résistance et à au moins 1,5 × ATR 4h ; objectif sous l'entrée. Risque = montant × ((stop − entrée) / entrée + 0,3 %) + frais.
- **Règle du choc** : mêmes pourcentages, appliqués à une hausse brutale. Longs et shorts **s'additionnent**, sans compensation.
- **Pas de short après une forte chute ni en peur extrême** (Fear & Greed < 25), sauf rebond déjà rejeté sous une résistance.
- Un stop de short ne se déplace que **vers le bas**. L'interdiction de l'app de dépasser le prix d'entrée est supposée symétrique, à vérifier.
- Format : action « Shorter » (exactement ce mot : le tableau de bord crée alors une position avec `sens: "short"`) ; `zoneMax` est ici le prix **sous** lequel ne plus entrer. Dans `config/alerts.json`, ajouter `"sens": "short"` ; stop en condition « au-dessus », objectif en condition « sous », et message « Clôture ton short ».

## 3. Univers autorisé

- Les cryptos de `config/universe.json`, si elles existent dans l'app (liste de l'app incomplète : Quentin signale celles qui manquent).
- Exclus : memecoins (DOGE, SHIB, PEPE, BONK, FLOKI, FARTCOIN, POPCAT, MOODENG…), cryptos dont le spread Kraken > 0,3 % ou le volume 24 h Kraken < 2 M$ (le brief ne montre que le volume Kraken, bien inférieur au volume mondial).
- Les prix du brief (Kraken) se sont révélés très proches de ceux de l'app (BTC 46 742 $ contre 46 747 $ le 6/12). Pour un ordre au marché, Quentin vérifie quand même le prix affiché dans l'app.
- **Actions** : seulement celles de `config/universe.json` marquées `"type": "action"` (section 3 bis). Les autres restent exclues.

## 3 bis. Règles propres aux actions

Une action peut sauter bien au-delà du stop entre la fermeture et l'ouverture de la bourse. Les règles de la section 2 s'appliquent, avec en plus :
- **Choix** : grandes actions très échangées, dont le prix Kraken (action tokenisée) est à 0,5 % près celui de l'app et le spread Kraken ≤ 0,3 % au moment du conseil. Le filtre de volume Kraken de 2 M$ ne s'applique pas : l'action s'échange surtout en bourse.
- **Achat uniquement pendant la séance américaine** (15h30-22h, heure de Bruxelles), hors jours fériés US. Un conseil préparé le matin est donc valable pour la séance.
- **Aucune position ouverte lors de la publication des résultats** de l'entreprise : vérifier la date par recherche web avant tout conseil, et à chaque passage tant qu'une position est ouverte.
- **Règle du choc : 15 %** par action, additionnée aux autres positions.
- **Pas de short sur les actions** pour l'instant.
- À confirmer par Quentin avant le premier achat : le stop loss de l'app fonctionne-t-il sur les actions, y compris hors séance ?

## 4. Méthode à chaque passage

1. **État** : lire le tableau de bord (solde, positions, décisions de Quentin). Si le solde date de plus de 24 h avec des positions ouvertes, le demander.
2. **Données** : lire `data/brief.md`. Vérifier sa fraîcheur : au-delà de 90 min, le signaler et compléter par recherche web.
3. **Contexte** : régime de marché (tendance 1 j et 4 h de BTC, sentiment, dérivés, agenda macro). Actualités : partir du brief, puis **recherches web ciblées** sur les 3 sujets au plus fort impact, les flux des ETF Bitcoin/Ether de la veille et tout événement de l'agenda dans les 48 h. Ne jamais affirmer une info non confirmée par une source.
4. **Gérer l'existant d'abord** : pour chaque position, le stop doit-il être resserré ? L'objectif ajusté ? La thèse est-elle invalidée (sortie anticipée) ?
5. **Chercher une opportunité ensuite**, seulement si le budget le permet. Exiger au moins **3 signaux indépendants concordants** parmi : tendance, niveau technique, momentum (RSI/MACD), volume, dérivés/sentiment, actualité. Configurations privilégiées : repli sur support ou moyenne mobile dans une tendance haussière ; cassure avec volume ; retournement après capitulation **confirmé** par une clôture.
6. **Dimensionner** selon la section 2 et vérifier chaque règle.
7. **Enregistrer** le conseil, mettre à jour les alarmes de prix (`config/alerts.json`) et prévenir Quentin, en lui donnant le stop loss et le take profit à régler dans l'app.

## 5. Format d'un conseil

| Champ | Contenu |
|---|---|
| Action | Acheter · Shorter · Ajuster le stop · Ajuster l'objectif · Fermer · Attendre |
| Crypto | symbole |
| Ordre | au marché maintenant · au marché quand l'alarme du niveau X sonne |
| Entrée | prix de référence (et zone acceptable : au-delà, ne pas entrer) |
| Montant | en $, arrondi |
| Stop | stop loss à régler dans l'app (ou niveau surveillé s'il est au-dessus de l'entrée), et pourquoi ce niveau |
| Objectif | take profit à régler dans l'app, et pourquoi ce niveau |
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
