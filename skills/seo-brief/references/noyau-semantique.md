# Section 6 du brief : noyau sémantique, carte des entités, triplets

Détail du skill `seo-brief`.

## 6. Noyau sémantique — 15 à 20 termes

Trois grappes, une par moment de la recherche :

- **Know** — comprendre : définitions, mécanismes, règles, questions PAA.
- **Why / When / Feel** — se reconnaître : points de douleur, situations
  déclenchantes, craintes et objections, longue traîne conversationnelle.
- **Do** — agir : verbe + mot-clé, étapes, coûts, délais, termes
  techniques, choix d'un prestataire.

Point de départ : le **champ sémantique commun** du rapport SERP (termes
présents sur au moins la moitié du top) et ses questions. Triez, ne
recopiez pas : un terme de navigation ou une marque concurrente n'a rien à
faire dans le noyau.

Plus : **entités nommées obligatoires** (organismes, normes, lois, outils,
lieux — ce que le Knowledge Graph relie au sujet) et **glossaire métier**
(le terme juste et son usage). Pas pour les caser : pour vérifier qu'aucun
sous-sujet n'est oublié. Export : `champ-semantique.csv`.

**La carte des entités**, livrée dans le brief et reprise telle quelle par
la rédaction et le score (`onpage_score.py --entites`) :

| Niveau | Combien | Exemple de contenu |
|---|---|---|
| Entité principale | 1 | le concept que la page doit « posséder » |
| Entités très liées | 3-6 | processus, étapes, documents, indicateurs sans lesquels le sujet n'est pas traité |
| Entités de contexte | 5-12 | produits, marques, normes, métiers, lieux, organismes |
| Attributs attendus | — | définition, étapes, coûts, durée, critères de choix, limites |

**Lacunes prioritaires** : entités et attributs présents chez au moins 3
pages du top 10 et absents de la page (ou de l'existant du site). Le mot-clé
exact n'a aucun quota : title, H1, première phrase, éventuellement un H2 et
une question de FAQ.

## Triplets et entités

Le brief liste les **triplets à affirmer** : 3 à 8 faits sous la forme
sujet — prédicat — objet, avec leur source et leur emplacement (réponse
directe, H2, FAQ), tirés de `memoire/triplets.csv` pour cette page ; un
fait absent du registre n'entre qu'avec une source nommée. Il liste aussi
les entités principales avec leur QID (`memoire/entites.csv`) et celle qui
va en `about`. Méthode, gabarit de la section et contrôle :
`seo-entites-triplets` (`scripts/triplets.py verifier`).

