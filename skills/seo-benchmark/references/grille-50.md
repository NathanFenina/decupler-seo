# Grille de la page premium : 50 critères, notés sur 100

Née sur un site en trois langues où elle a fixé le seuil de publication, généralisée
pour tous les sites. Elle sert à prouver qu'une page **bat le top 5**, pas seulement
qu'elle est « propre ».

Chaque critère vaut **0** (absent ou faux), **1** (partiel) ou **2** (pleinement
rempli). Total sur 100. **Seuil de publication : 85/100**, et **aucun 0** sur les
critères marqués ★ (bloquants). `[auto]` = mesuré par
`.claude/decupler-seo/scripts/scores_page.py` (ou le script de notation du projet) ;
`[jugé]` = noté avec une preuve en une ligne (citation, chiffre, URL). **Une note sans
preuve vaut 0.** La note est donnée par un relecteur distinct de l'auteur (agent
`seo-relecteur` ou skill de relecture du projet) : une page auto-notée ne compte pas.

Site multilingue : la grille s'applique **à chaque langue séparément**.

## A. Intention et marché (6 critères, 12 points)

| # | Critère | Mode |
|---|---|---|
| A1 ★ | L'intention dominante lue sur la SERP réelle (top 5 du jour) est servie dès le premier écran : le format (guide, comparatif, outil, liste) est celui que Google montre | jugé |
| A2 | Mot-clé principal et 3 à 6 secondaires choisis avec volume et difficulté mesurés, consignés dans la cartographie | jugé |
| A3 ★ | Aucune cannibalisation : aucune autre page du site ne vise le même mot-clé principal ni la même intention (cartographie, Search Console) | jugé |
| A4 | Le prompt IA principal est identifié, et la page y répond en une phrase citable | jugé |
| A5 | Le benchmark top 5 + 3 réponses IA est écrit, avec la grille « faire mieux » | jugé |
| A6 ★ | La page bat la meilleure concurrente sur au moins 5 axes de la grille « faire mieux », chacun prouvé | jugé |

## B. Contenu et valeur ajoutée (10 critères, 20 points)

| # | Critère | Mode |
|---|---|---|
| B1 ★ | Toutes les questions des « Autres questions posées », des recherches associées et des réponses IA du benchmark sont couvertes (liste cochée) | jugé |
| B2 ★ | Tout ce qui s'affirme (chiffre, délai, règle, organisme compétent, conséquence) a sa ligne datée et sourcée dans `memoire/faits.md` ou une source officielle ouverte ; sans ligne, on coupe. Aucune contradiction avec une autre page | jugé |
| B3 | Information gain : au moins 3 éléments que le top 5 n'a pas (règle vérifiée sur texte officiel, cas limite, tableau comparatif, coût poste par poste, piège, délai réel, retour de terrain) | jugé |
| B4 | Au moins un bloc d'utilité concrète : tableau, checklist, étapes avec durée et acteur, outil, modèle | auto |
| B5 | Cas particuliers traités selon le sujet (profil du lecteur, pays, statut, budget, contrainte réglementaire) | jugé |
| B6 | Les limites sont dites honnêtement (ce qui reste à confirmer, ce qui dépend d'un tiers, ce qui n'est pas garanti) | jugé |
| B7 | Le « En bref » (3 à 5 phrases) répond seul à la question : un chiffre, une règle, un délai ou une date dans chaque phrase | auto + jugé |
| B8 | Profondeur au niveau du marché : longueur utile au moins égale à la médiane du top 3 (sans remplissage), ou format plus court justifié par écrit | auto + jugé |
| B9 | Fraîcheur : dates de publication et de mise à jour renseignées et récentes, changements récents signalés | auto |
| B10 | Aucune promesse invérifiable, aucune preuve inventée, aucune formule interdite par `memoire/marque.md` et `memoire/decisions.md` | auto + jugé |

## C. Rédaction humaine (8 critères, 16 points)

| # | Critère | Mode |
|---|---|---|
| C1 ★ | Zéro tic d'écriture générée (`humanisation.py`, `controle_contenu.py`) | auto |
| C2 | Première phrase de chaque section = la réponse (30 mots au plus), pas un préambule | auto + jugé |
| C3 | Phrases courtes en moyenne (22 mots au plus ; 26 en arabe), aucune au-delà de 45 mots | auto |
| C4 | Paragraphes de 4 phrases au plus ; listes et tableaux là où l'œil cherche | auto |
| C5 | Voix de la marque (`memoire/style.md`) : on parle au lecteur de son projet, pas de nous | jugé |
| C6 | Pas de remplissage : chaque paragraphe apporte un fait, une règle, un conseil ou un exemple | jugé |
| C7 | Jamais d'attribution en tête de phrase (« selon », « d'après », « according to ») : le texte officiel devient sujet ou la source passe entre parenthèses. Site multilingue : chaque langue écrite pour son public, pas traduite | jugé |
| C8 | Exemple chiffré, étiqueté « exemple illustratif », quand le sujet parle de coûts ou de délais | jugé |

## D. Structure et questions (6 critères, 12 points)

| # | Critère | Mode |
|---|---|---|
| D1 | Un seul H1 avec le mot-clé principal ; title de 60 caractères au plus, mot-clé en tête | auto |
| D2 ★ | Au moins 60 % des H2 sont des questions réelles des internautes (PAA, forums, prompts), avec leurs mots | auto + jugé |
| D3 | 5 à 9 sections, dans l'ordre du parcours du lecteur (est-ce possible ? → conditions → étapes → coûts → délais → pièges → après) | auto + jugé |
| D4 | FAQ de 5 à 8 questions qui ne doublonnent pas les H2, réponses autonomes de 40 à 80 mots | auto |
| D5 | Ancres courtes, sommaire lisible (titres de 70 caractères au plus) | auto |
| D6 | Mot-clé dans H1, title et un H2 ; secondaires naturels dans les H2 ou la FAQ ; jamais une phrase forcée pour la densité | auto |

## E. SEO on-page et maillage (6 critères, 12 points)

| # | Critère | Mode |
|---|---|---|
| E1 | Meta description de 140 à 160 caractères : bénéfice, mot-clé, élément concret | auto |
| E2 | Mot-clé principal dans les 2 premières phrases | auto |
| E3 | 5 liens internes ou plus dans le texte : parent, sœurs, page qui convertit | auto |
| E4 | Pages liées cohérentes avec le cocon (3 à 6) | auto |
| E5 | 3 à 8 sources officielles ou de référence, en https, ouvertes et datées | auto |
| E6 | Liens retour prévus : 2 pages existantes au moins renverront vers la nouvelle, hors pages en mesure | jugé |

## F. Données structurées, entités, triplets (6 critères, 12 points)

| # | Critère | Mode |
|---|---|---|
| F1 ★ | JSON-LD valide sans erreur (`schema_validate.py --strict`), en @graph avec le socle du site | auto |
| F2 | Entités principales nommées avec leur nom officiel exact, reliées à Wikidata quand elles y existent | jugé |
| F3 | Faits clés en triplets explicites (sujet, prédicat, objet) dans le « En bref » et la première phrase des sections | jugé |
| F4 | Une seule valeur par fait sur tout le site (`triplets.py coherence`) | auto |
| F5 | 3 chiffres ou faits clés mis en avant, chacun relié à sa source | auto |
| F6 | Dates exactes et auteur réel relié à sa page | auto |

## G. UX et conversion (5 critères, 10 points)

| # | Critère | Mode |
|---|---|---|
| G1 | Le premier écran mobile (390 × 844) montre le H1, la réponse directe et le CTA principal ; capture vérifiée | jugé |
| G2 | CTA de fin propre au sujet ; page qui vise un service vendu : tableau de frais publics daté, réponse « combien / combien de temps / quels documents » dans les 100 premiers mots | auto + jugé |
| G3 | Lisible en 30 secondes : en bref, tableau, étapes, gras sur les chiffres clés ; jamais plus de 3 paragraphes de suite sans élément visuel | jugé |
| G4 | Réassurance honnête près des points de décision : sources datées, engagements écrits | jugé |
| G5 | Rendu propre à 390 px (et en RTL pour l'arabe) : tableaux, puces, aucun débordement | jugé |

## H. Images et médias (3 critères, 6 points)

| # | Critère | Mode |
|---|---|---|
| H1 | Image de couverture pertinente et distincte des pages voisines, crédit indiqué | jugé |
| H2 | Si le sujet s'y prête : schéma, tableau visuel ou capture officielle qui aide à comprendre ; jamais d'image décorative | jugé |
| H3 | Images légères, `alt` descriptif dans la langue de la page, dimensions fixées | auto |

## Lecture du score

- **95 à 100** : référence du marché. À citer comme modèle dans `memoire/apprentissages.md` si la mesure à J+28 suit.
- **85 à 94** : publiable.
- **70 à 84** : à retravailler (2 boucles au plus), les ★ et les 0 d'abord.
- **Sous 70** : revoir l'angle, le benchmark ou l'intention est mal lu. Au troisième échec, l'humain tranche ; la page ne part pas.
