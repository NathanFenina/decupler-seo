---
name: seo-maillage-interne
description: >
  Conçoit et applique le maillage interne : orphelines, flux d'autorité vers
  les pages qui convertissent, liens entrants dosés selon la force de la page
  (maillage_entrant.py), ancres variées, profondeur. Déclencher sur « maillage
  interne », « liens internes », « ancres », « pages orphelines », « PageRank
  interne », « relier mes articles ».
---

# Maillage interne — le levier le plus sous-estimé

## Critère de réussite

- **Ce qui doit sortir** : le plan de liens exécutable ligne par ligne (page source, ancre, page cible, raison).
- **C'est fini quand** : aucun lien existant supprimé, ancres variées et jamais deux dans la même phrase, aucune page en mesure touchée (`journal.py en-mesure`), le type « maillage » ne « nuit » pas sur ce site (`memoire/apprentissages.md`), chaque lien posé est journalisé.
- **Avant de rendre** : je vérifie moi-même chaque point ci-dessus ; un point non tenu, je le corrige ou je le signale en tête de ma réponse, je ne le tais pas.

C'est la seule variable de ranking que vous contrôlez à 100 %, qui ne coûte
rien, et qui produit un effet en 2-4 semaines. Et c'est celle que presque
personne ne travaille sérieusement.

**Sans projet configuré, sans données ni accès** (dossier vide, pas de
Search Console, pas d'outil web) : ne vous arrêtez pas sur une question.
Livrez tout de suite ce qui ne dépend pas des données — la méthode appliquée
au cas, un exemple rempli, le livrable type avec des emplacements
`[à compléter : …]` — puis, en fin de réponse, la liste de ce qu'il faut
fournir pour la version chiffrée. Aucun chiffre inventé.

## L'essentiel — ce qui ne se négocie pas

0. **Mesurer avant de recommander.** Dès qu'un export des liens existe
   (`donnees/liens.csv`, ou `crawl_site.py --liens`), lancez d'abord
   `maillage_entrant.py` sur la page à renforcer : c'est lui qui donne la
   force de la page, donc le nombre de liens à ajouter, et les ancres
   concurrentes. Ne jugez jamais la force à l'œil.

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/maillage_entrant.py" --liens donnees/liens.csv \
     --pages donnees/crawl.csv --gsc donnees/gsc-pages.json --cible <url> \
     --mot-cle "<mot-clé>" --entites "<entités liées>" --marque "<marque>"
   ```
1. **Liens contextuels**, dans le texte ; un lien de menu ou de pied de page ne compte presque pas.
2. **Dosés selon la force de la page** (faible 4-5, moyenne 2-3, forte 1-2), pas un maximum.
3. **Ancre exacte une seule fois**, sur la source la plus puissante ; ailleurs des ancres partielles ou par entité, jamais deux fois la même.
4. **Corriger les ancres concurrentes** (le mot-clé envoyé vers une autre URL) en **changeant l'ancre** : la rediriger vers la page cible ferait une deuxième ancre exacte si une autre source la porte déjà.

## Étape 1 — Cartographier

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/crawl_site.py" <url> --exporter crawl.csv
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/internal_pagerank.py" crawl.csv
```

Vous obtenez par page : liens entrants internes, liens sortants, profondeur,
score d'autorité interne. Sur WordPress, ajoutez la carte du maillage
**contextuel** — les liens du corps, sans menu ni pied de page :

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wp.py" carte       # → donnees/carte-contenu.csv
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wp.py" maillage    # qui devrait lier les pages peu liées
```
 Croisez avec GSC (impressions, position) et GA4
(conversions) — sans ces deux dimensions, vous optimisez à l'aveugle.

## Étape 2 — Les 5 diagnostics

### 1. Pages orphelines
Zéro lien interne entrant. Elles ne recevront jamais d'autorité.

Priorisez celles qui ont déjà des impressions : une orpheline à
2 000 impressions/mois qui reçoit 3 liens bien placés bouge en trois
semaines. C'est le gain le plus rapide de tout le SEO.

### 2. Pages qui convertissent et sont sous-liées
Croisez GA4 (conversions) avec le nombre de liens entrants. Le constat
habituel : la page « devis » reçoit 2 liens contextuels, la page « mentions
légales » en reçoit 400 (le footer).

Objectif : des **liens contextuels** (dans le corps du texte — un lien de
footer ou de menu ne transmet presque rien en comparaison), **dosés selon la
force de la page** : faible → 4-5 liens de plus, moyenne → 2-3, forte → 1-2
(ou seulement corriger les ancres). Ancre exacte une seule fois, sur la
source la plus puissante ; ailleurs ancres partielles ou par entité, jamais
deux fois la même. Outil : `scripts/maillage_entrant.py` (liens existants,
ancres concurrentes, opportunités dosées), à partir de
`crawl_site.py --liens`.

**Option projet — satellites isolés** : certains clients veulent que les
articles d'une même série ne se lient pas entre eux et lient tous une page
service. C'est une règle de `memoire/decisions.md`, pas le défaut : par
défaut, le maillage intra-silo reste prioritaire.

### 3. Profondeur excessive
Toute page qui rapporte doit être à 3 clics maximum de la home. Au-delà de
4, elle est crawlée rarement et positionnée mal.

Le correctif passe par le maillage (ajouter des liens depuis des pages peu
profondes), pas par la réorganisation des URL — qui coûte bien plus cher.

### 4. Culs-de-sac
Pages sans lien sortant interne. Elles absorbent sans redistribuer, et
l'utilisateur n'a nulle part où aller. Fréquent sur les vieux articles.

Minimum : 2-3 liens sortants pertinents.

### 5. Ancres
- **Sur-optimisation** : la même ancre exacte répétée 40 fois vers la même
  page. Diversifiez.
- **Ancres vides** : « cliquez ici », « en savoir plus », « ce lien ». Elles
  ne transmettent aucun signal sémantique. Remplacez-les systématiquement.
- **Ancres génériques répétées** : « nos services » depuis 50 pages, sans
  variation.

## Étape 3 — Les règles d'un bon lien

| Règle | Pourquoi |
|-------|----------|
| **Contextuel avant tout** | Un lien dans un paragraphe pèse bien plus qu'un lien de bloc « articles liés » |
| **Ancre descriptive** | Elle dit à Google et au lecteur ce qu'il trouvera |
| **Ancre variée** | Exacte, partielle, longue traîne, marque — mélangez |
| **Haut de page** | Un lien dans les 30 % supérieurs est mieux valorisé |
| **Pertinence thématique** | Un lien entre deux sujets sans rapport ne sert à personne |
| **Quantité raisonnable** | 5-15 liens internes contextuels par page. 80 liens diluent tout |
| **Cohérence du silo** | Priorité aux liens intra-silo |

### Poser un lien sans abîmer le texte

- **L'ancre est une expression déjà présente.** On n'ajoute pas une phrase
  pour caser un lien. Si aucune ancre naturelle ne se présente, soit le lien
  n'est pas pertinent, soit il manque une idée au texte, et c'est souvent
  la seconde : écrire la phrase utile, le lien s'y ancre tout seul.
- **Jamais dans un titre (Hn)**, une légende, un lien existant, un bloc de
  code. Un lien au plus par paragraphe.
- **Jamais en contexte négatif.** Une ancre posée sur « méthode opaque » ou
  « erreur à éviter » associe la page liée à une mauvaise pratique. Le
  compte se vérifie par script, le sens non : relire chaque ancre avec ses
  50 caractères avant et après.
- **Jamais l'ancre du mot-clé principal de la page courante**, ni un lien
  vers elle-même.
- **Pas de bloc « À découvrir aussi » en pied de contenu** pour remplir un
  quota : il est ignoré des lecteurs et pèse peu. Les liens vont dans le
  fil du texte.
- **Dictionnaire d'ancres** quand on pose des liens en lot : pour chaque
  cible, ses expressions du plus spécifique au plus générique ; la générique
  ne sert que si aucune spécifique n'est trouvée. Le remplacement ne touche
  que les nœuds de texte, hors des zones interdites ci-dessus.
- **Lot programmé sur plusieurs semaines : un contenu ne lie que ceux déjà
  en ligne le jour de sa parution.** Triez le lot par date de publication
  et n'autorisez que les prédécesseurs ; le premier du lot ne lie que des
  pages permanentes. Sinon chaque article publie des liens vers des pages
  qui n'existent pas encore.
- **Jamais vers une URL supprimée** : un site qui renvoie 410 (et non 404)
  sur ses pages retirées trompe un contrôle qui ne cherche que les 404.
  Gardez la liste des URL vivantes à jour avant chaque lot.

## Étape 4 — Le plan, exécutable ligne par ligne

Le livrable n'est pas une carte. C'est une liste d'actions :

| # | Depuis | Vers | Ancre | Où | Raison |
|---|--------|------|-------|-----|--------|
| 1 | /blog/fuite-eau | /services/plomberie | dépannage plomberie à Lyon | §2, après « appeler un professionnel » | Orpheline · 2 100 impressions |
| 2 | /blog/prix-chaudiere | /services/chauffage | installation de chaudière | intro | Page de conversion sous-liée |
| 3 | /services/plomberie | /blog/fuite-eau | que faire en cas de fuite | section interventions | Lien retour du silo |

Chaque ligne doit être applicable par quelqu'un qui ne réfléchit pas. Si
l'exécutant doit choisir où mettre le lien, le plan est incomplet.

## Étape 5 — Appliquer

**Mode autonomous + CMS branché** → application directe. Sauvegarde de
l'état d'origine avant chaque modification. Sur WordPress,
`wp.py maillage --cible <url> --appliquer` pose le lien sur une ancre déjà
présente dans le texte, en révision à valider pour une page en ligne ;
sans ancre, le lien est listé à placer à la main.

**Sinon** → le CSV, ligne par ligne. Comptez 2-3 minutes par lien à la main.

Rythme conseillé : **20 à 30 liens par semaine**. Poser 400 liens internes en
une journée sur un site qui n'en avait pas est un changement brutal. Étalez.

## Étape 6 — Mesurer

Enregistrez les positions de départ des pages ciblées. Reprenez à J+30.

L'effet typique d'un maillage bien fait : +3 à +8 positions sur les pages
qui passent de 0-2 à 10+ liens entrants contextuels. C'est mesurable, et
c'est gratuit.

## Le maillage à l'échelle

Sur un gros site, définissez des règles automatiques plutôt que des liens
individuels :

- Chaque article lie vers sa page catégorie (remontée d'autorité)
- Chaque page catégorie lie vers ses 10 articles les plus récents
- Bloc « articles liés » calculé par similarité sémantique, pas par date
- Fiche produit → catégorie parente + 4 produits proches
- Une page hub par silo, liée depuis la navigation principale

Attention : les blocs automatiques génèrent des liens de faible valeur. Ils
complètent les liens contextuels, ils ne les remplacent pas.

## Livrables

- `MAILLAGE.md` — diagnostic complet
- `liens-a-poser.csv` — le plan exécutable
- `orphelines.csv` — priorisées par impressions
- `autorite-interne.csv` — le PageRank interne par page
- `baseline-positions.json` — pour mesurer à J+30

## Règles apprises

Règles nées des retours humains, des relectures et des mesures à J+28, datées. Elles priment sur le reste du skill quand elles le contredisent.

- 2026-11-29 · Sur un projet, lire d'abord les « Règles par skill » de `memoire/apprentissages.md` et les « Règles apprises » des skills `projet-*` : une règle tirée des mesures du site prime sur ce skill (socle des 10 réglages)
- 2026-11-29 · Aucune conclusion sur une page avant J+28 et aucune retouche d'une page en mesure (`journal.py en-mesure --url …` rend 1) (socle des 10 réglages)
