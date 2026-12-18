---
name: seo-veille-qualite
description: >
  Chaque mois, relit les pages déjà publiées face à la SERP du moment : note
  sur 100 (intention, valeur et gap sémantique, concurrence, GEO, on-page),
  historique des scores, pages les plus faibles d'abord, corrélation avec les
  mesures J+28. Déclencher sur « veille qualité », « relire mes pages », « quelles
  pages améliorer », et le premier vendredi du mois. Pas pour une page neuve →
  seo-benchmark ; pas pour élaguer → seo-audit-contenu.
---

# Veille qualité : relire les pages publiées, chaque mois

Une page optimisée il y a trois mois n'est plus forcément la meilleure : la SERP
bouge, les concurrents réécrivent, les IA citent d'autres sources. Ce skill
repasse sur les pages qui comptent, les note avec une grille fixe, garde
l'historique, et vérifie que la grille prédit vraiment les gains mesurés.

## Règles critiques

- **Une note sans preuve vaut 0.** Chaque critère jugé porte une preuve d'une
  ligne (citation, chiffre, URL du concurrent, réponse d'IA).
- **Ne jamais modifier une page en cours de mesure** (`journal/modifications.csv`,
  `date_mesure` > aujourd'hui), sauf correction factuelle. On prépare la
  correction, on l'applique à la sortie de mesure.
- **Lire `memoire/apprentissages.md` avant de proposer** : un type de
  modification qui « nuit souvent » sur ce site ne se propose plus sans raison.
- Niveaux d'autonomie du projet : titles, metas, FAQ, maillage et
  enrichissements = automatique ; réécriture d'une section qui ranke =
  validation.

## Grille (100 points)

Détail des critères, barème 0/1/2 et preuves attendues :
`references/grille-veille.md`. Cinq blocs de 20 points :

| Bloc | Ce qu'on compare | Source |
|---|---|---|
| A. Intention et SERP actuelle | format attendu, intention, cannibalisation | SERP relue ce mois-ci (`serp_concurrents.py`) |
| B. Valeur et gap sémantique | entités et questions couvertes, information gain | top 5 + PAA + réponses IA |
| C. Concurrence | axes de la grille « faire mieux » encore battus | `seo-benchmark`, relu |
| D. GEO | réponse directe citable, triplets, citée ou non par les IA | `geo-citation-tracker`, relevé IA |
| E. On-page et confiance | `onpage_score.py` ramené sur 20, faits sourcés | script + `memoire/faits.md` |

## Déroulé mensuel

1. **Choisir les pages** : les pages prioritaires de la config
   (`projet.pages_prioritaires`) et celles de la cartographie qui ont des
   impressions ; au plus 10 par mois, en commençant par
   `veille_qualite.py classement` (les plus faibles et les plus anciennes notes).
2. **Pour chaque page** : relire la SERP et le top 5 du moment, lancer
   `onpage_score.py <url> "<mot-clé>" --entites "<entités du top 5>" --json`,
   relever le prompt principal sur les moteurs IA, noter les 5 blocs avec
   preuves, puis enregistrer :
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/veille_qualite.py" ajouter \
     --url <url> --motcle "<mot-clé>" --a 16 --b 12 --c 10 --d 8 --e 17 \
     --position 11.4 --impressions 820 --note "top 5 : X a ajouté un comparatif"
   ```
3. **Classer** : `veille_qualite.py classement` (score, évolution sur le mois
   précédent, bloc le plus faible). Priorité aux pages faibles en position 8 à
   30 avec des impressions : l'effort y paie le plus vite.
4. **Corriger** : pour les 3 premières, liste de corrections précises (texte
   proposé pour une phrase, un H2, une FAQ), effort S/M/L, niveau d'autonomie ;
   appliquer ce qui est automatique et hors mesure, journaliser
   (`seo-journal-mesure`), mettre le reste « à valider ».
5. **Vérifier la grille** : `veille_qualite.py correler`. Si les pages à 80 et
   plus ne gagnent pas plus souvent à J+28 que les autres, un bloc est mal
   pondéré : le signaler dans le rapport, ne pas changer la grille seul.
6. **Rapport** : `rapports/qualite/AAAA-MM.md` (moyenne, évolution, critères
   les plus souvent ratés, actions). Un critère raté sur 3 pages ou plus devient
   une règle dans `memoire/decisions.md` ou un skill `projet-*` ; s'il vaut pour
   tous les sites, une remontée (`projet.py remonter`).

## Entre deux passages : la rotation de la semaine

Le passage mensuel ne suffit pas sur les pages qui vendent : un concurrent peut
passer devant en dix jours. Chaque vendredi, l'autopilote relit **3 pages** face
au top 5 du jour, dans cet ordre de priorité :

1. les pages qui **perdent** (verdict « perte » à J+28, ou position en recul sur
   la requête principale, 28 jours contre les 28 précédents) ;
2. les pages **presque en page 1** (position 8 à 20) sur une requête à intention
   d'achat ;
3. les pages dont le **benchmark a plus de 60 jours** ou n'existe pas, les pages
   de service d'abord.

Pour chacune : top 5 et 2 meilleures pages concurrentes lues, réponse des IA sur
le prompt principal, et **chaque montant, délai ou règle de la page revérifié sur
la source officielle**. Un fait qui a changé se corrige d'abord dans
`memoire/faits.md`, puis sur toutes les pages qui l'utilisent (une valeur par
fait). La comparaison va dans le benchmark de la page, section « Veille du
<date> » : axe, meilleur concurrent, nous, écart, action.

Actions, de la plus rentable à la moins rentable, **toujours par ajout** :
réponse plus directe en tête du H2 qui porte la requête qui monte ; question
absente ajoutée (H2 ou FAQ) avec une réponse citable ; chiffre ou règle mis à
jour, daté, sourcé ; tableau, exemple chiffré ou étape manquante ; title et meta
en dernier. Une page en cours de mesure : la veille se fait, la mise à jour
attend la date de mesure. Ce qui fait gagner les concurrents sur plusieurs pages
(format, angle, type de preuve) va dans `memoire/carnet-redaction.md` ; confirmé
au passage mensuel, il devient une règle ou une remontée.

## Mode dégradé

Sans SERP en direct ni relevé IA : noter A, B, C et D sur la dernière SERP
enregistrée (`recherche/serp-*.md`) en le signalant (« SERP du JJ/MM »), et
noter E normalement. Une page sans aucune SERP enregistrée n'est pas notée sur
A à D : on la liste « à relever ».

## Règles apprises

Règles nées des retours humains, des relectures et des mesures à J+28, datées. Elles priment sur le reste du skill quand elles le contredisent.

- 2026-11-29 · Mesuré sur un site de services B2B multilingue : la réécriture d'une section qui rankait a fait perdre 6 fois sur 7, le changement de title 2 fois sur 3. Sur une page qui ranke, on ajoute (réponse, question, chiffre, tableau) ; réécrire ou changer le title passe par une validation (bilan J+28 remonté)
- 2026-11-29 · Aucune conclusion sur une page avant J+28 et aucune retouche d'une page en mesure (`journal.py en-mesure --url …` rend 1) (socle des 10 réglages)

