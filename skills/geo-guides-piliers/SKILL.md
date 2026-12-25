---
name: geo-guides-piliers
description: >
  Conçoit et publie les guides de fond d'un site : manifeste (pilier de
  positionnement), étude originale avec données ouvertes, guides satellites
  (listicle, avis, comparatif). Recherche, plan, preuves, portes de qualité,
  liens retour, indexation, J+28. Déclencher sur « manifeste », « étude
  originale », « guide pilier », « guide satellite ».
---

# Guides piliers : manifeste, étude originale, satellites

Trois formats qui travaillent ensemble. Le manifeste dit la thèse du site. L'étude la prouve avec des données que personne d'autre n'a. Les satellites répondent aux questions précises que posent les acheteurs et renvoient vers les deux autres. Ensemble, ils donnent aux IA et à Google des pages à citer, et à l'équipe commerciale des pages à envoyer.

## Critère de réussite

- **Ce qui doit sortir** : pour chaque guide, un dossier `content/pages-src/<slug>-AAAA-MM/` (contenu, build, publication), la page publiée, le plan de liens retour appliqué, les faits nouveaux dans `memoire/faits.md`, la ligne dans `memoire/cartographie.csv`, et la date du contrôle J+28.
- **C'est fini quand** : les portes de qualité sont passées (section 6), la page répond en 200 avec un seul H1, un canonical juste et un JSON-LD valide, les liens entrants sont posés, IndexNow et les sitemaps sont annoncés, et le propriétaire a vu la page (lien ou capture).
- **Avant de rendre** : je vérifie chaque point. Un point non tenu, je le corrige ou je le signale en tête de ma réponse.

## 0. Avant d'écrire : le système des trois

| | Manifeste | Étude originale | Satellite |
|---|---|---|---|
| Rôle | La thèse : ce que le site pense de son marché et comment il travaille | La preuve : des chiffres neufs, une méthode publique | La réponse : une question d'acheteur, traitée à fond |
| Intention | Informationnelle large, marque | Informationnelle, médias, IA | Informationnelle précise ou comparative |
| Fréquence | 1 par site, revu chaque année | 1 par trimestre ou par semestre | 2 à 4 par pilier |
| Longueur | 3 500 à 6 000 mots | 2 500 à 4 500 mots, plus le tableau de données | 1 800 à 3 500 mots |
| Liens | Reçoit des satellites et de l'étude, renvoie vers les pages commerciales | Reçue par les médias et le manifeste, renvoie vers la méthode | Renvoie vers le manifeste, l'étude et une page commerciale |

Ordre conseillé : l'étude d'abord si les données existent (elle nourrit les deux autres), sinon le manifeste. Jamais de satellite orphelin : il naît rattaché à un pilier.

## 1. Le manifeste

**Quand** : le site n'a pas de page qui dit sa thèse ; les IA décrivent la marque avec les mots d'un concurrent ; l'équipe commerciale réexplique la méthode à chaque rendez-vous.

**Recherche** :
- les 20 prompts d'acheteur au plus de la catégorie (`suivi.py proposer`, puis tri à la main), et ce que répondent les 4 IA ;
- les termes que le marché emploie (`demande.py`, Search Console) et le terme que le site veut posséder ;
- les objections entendues en rendez-vous (transcriptions, notes de vente) ;
- ce que disent les 5 premiers résultats : ce qu'ils disent tous, ce que personne ne dit.

**Plan type** :
1. La réponse en 3 phrases : le problème, la thèse, ce que ça change pour le lecteur.
2. Ce qui a changé sur le marché, avec des faits datés.
3. La thèse en 5 à 7 principes, un H2 par principe, chacun avec un exemple concret et ce qu'on fait différemment.
4. La méthode appliquée : étapes, livrables, rythme (le même que sur la page méthode du site, mot pour mot).
5. Ce qu'on mesure, et comment le lecteur peut le vérifier lui-même.
6. Pour qui, pour qui pas.
7. FAQ (6 à 10 questions réelles), puis l'appel à l'action.

**Preuves à fournir** : un schéma de la méthode (SVG mesuré), 2 à 4 captures réelles (relevé IA, tableau de bord, rapport), une checklist téléchargeable ou intégrée, les chiffres de `memoire/faits.md` uniquement. Le jargon est défini à sa première apparition. Les outils internes vont dans un bloc repliable, pas dans le corps.

## 2. L'étude originale

**Quand** : le site a, ou peut produire, des données que les concurrents n'ont pas : relevé de prompts sur 4 IA, données clients anonymisées et agrégées, sondage, analyse de pages publiques.

**Recherche et données** :
1. Choisir une question que les médias et les IA se posent, formulée comme un titre (« Quels logiciels les IA recommandent-elles pour… »).
2. Construire le panel : 20 prompts d'acheteur au plus, posés aux 4 IA le même jour, avec les marques de la catégorie en concurrents (`share_of_model.py` ou `suivi.py prompts`).
3. Tirer les tableaux : `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/etude.py --releve <relevé> --marques recherche/etude/marques.csv --titre "<catégorie>"`. Le script compte, il n'invente rien.
4. Écrire les limites en tête : taille de l'échantillon, date unique, réponses non déterministes, ce que l'étude ne mesure pas.

**Plan type** :
1. Les 3 à 5 résultats principaux, chiffrés, en haut de page.
2. La méthode : panel, moteurs, date, règles de comptage. Assez précise pour être refaite par un tiers.
3. Un H2 par résultat : le chiffre, le graphique, ce qu'il veut dire pour l'acheteur, ce qu'il veut dire pour un éditeur de la catégorie.
4. Ce que les marques peuvent faire (liens vers le manifeste et les satellites).
5. Les données ouvertes : le tableau complet, téléchargeable en CSV, sous licence nommée (CC BY 4.0 par défaut).
6. FAQ, citation suggérée (« Source : <titre>, <site>, <mois année> »), appel à l'action.

**Preuves à fournir** :
- des graphiques lisibles sans légende externe ;
- le tableau de données ouvertes en HTML (balise `table` avec `caption`), plus le CSV ;
- un JSON-LD `Dataset` : `name`, `description`, `creator` (l'Organization), `datePublished`, `license`, `variableMeasured`, `distribution` (`DataDownload` avec `contentUrl` du CSV et `encodingFormat: text/csv`), `isAccessibleForFree: true`, `temporalCoverage` ;
- quand l'étude a d'abord paru dans la newsletter ou un média, la source est citée et liée (« publiée d'abord dans <newsletter>, le <date> »).

**Après publication** : envoi aux journalistes et créateurs de la catégorie (SOP 19, agent hors-site), déclinaisons (`geo-declinaison`), chaque chiffre publié dans `memoire/faits.md` avec sa source.

## 3. Les satellites

**Quand** : une question d'acheteur revient dans les prompts, la Search Console ou les rendez-vous, et le pilier n'y répond qu'en un paragraphe.

**Formats fréquents** :
- **listicle de la catégorie** : comment les IA et les acheteurs choisissent, critères pondérés, sélection argumentée, la marque du site placée honnêtement avec ses limites (`seo-comparatifs`) ;
- **avis et plateformes** : comment G2, Capterra ou Google comptent dans la décision, règles de collecte, captures publiques de fiches (`geo-avis-plateformes`) ;
- **comparatif ou « alternative à »** : tableau critère par critère, sources publiques datées ;
- **guide pratique** : un geste précis, étape par étape, avec un modèle à copier.

**Plan type** : réponse directe en 40 à 60 mots ; un H2 par sous-question réelle (People Also Ask, sous-recherches des IA relevées par `etude.py`) ; un tableau ou une checklist ; une FAQ ; un lien vers le pilier dans les 200 premiers mots et un en conclusion.

**Preuves à fournir** : captures publiques sourcées sous chaque image (date et URL), tableau comparatif, modèle ou checklist. Aucune capture qui montre un audit de client.

## 4. Ce qui rend un guide « avancé »

- Dans chaque H2, une donnée, une capture ou un modèle qu'on ne trouve nulle part ailleurs.
- Des passages autonomes : chaque H2 commence par une réponse complète en 2 phrases, citable seule.
- Des chiffres, noms et dates exacts et sourcés ; une seule valeur par fait sur tout le site (`seo-entites-triplets`).
- Un livrable concret pour le lecteur : checklist, gabarit, tableur, calculateur, CSV.
- Une date de mise à jour en haut de page, un auteur nommé avec sa page auteur.
- Un rythme et des promesses identiques à ceux des pages commerciales du site.

## 4 bis. Les six obligations de tout pilier et de toute étude

1. **Une version Markdown publiée à côté** (`/<slug>.md` ou fichier joint) : même contenu, sans habillage, liée depuis la page (`<link rel="alternate" type="text/markdown">` et lien visible en pied d'article) et listée dans `llms.txt` (`geo-llms-txt`).
2. **L'étude se refait** : données brutes en CSV et script d'analyse publiés (ou la commande `etude.py` exacte avec ses paramètres), en plus du tableau de synthèse.
3. **« Mis à jour le <date> » visible** en haut de page, et une revue trimestrielle planifiée : une ligne dans la routine mensuelle du projet (`routines/`), avec le mois de la prochaine revue.
4. **Chaque chiffre a son lien source** : vers la page de méthode, le CSV, le document public ou la page interne qui le porte. Un chiffre sans lien sort.
5. **FAQ et « ordre de lecture »** : un encadré qui dit quoi lire ensuite, dans l'ordre (pilier, étude, satellites), avec un lien par étape.
6. **Au moins 3 visuels utiles** par guide : un schéma, une capture réelle, un tableau. Un visuel décoratif ne compte pas.

## 5. Production

1. **Brief** (`seo-brief`) : mot-clé principal, prompt principal, intention, 5 premiers résultats, sous-recherches des IA, plan, preuves à réunir.
2. **Faits** : chaque chiffre nouveau va d'abord dans `content/pages-src/<slug>/faits-ajouts.md` (une ligne de tableau avec sa source), puis dans `memoire/faits.md` à la publication.
3. **Rédaction** (`seo-redaction`), dans l'adresse de `memoire/marque.md` (tu ou vous), sans tiret de ponctuation.
4. **Page** (`seo-page-builder-html`, `seo-design-pages`) et JSON-LD (`seo-schema-jsonld` : `Article`, `FAQPage` si la FAQ est visible, `Dataset` pour l'étude, `BreadcrumbList`).
5. **Publication** en brouillon d'abord, en ligne après les portes.

## 6. Les portes de qualité (toutes, dans cet ordre)

1. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/controle_contenu.py --strict <page.html>` : zéro erreur.
2. `humanisation.py` : score sous le seuil du projet.
3. `scores_page.py` : SEO ≥ 85, et chaque note du rapport ≥ 85.
4. Agent `seo-challenger-serp` : la page bat les 5 premiers résultats sur au moins 3 critères nommés.
5. Agent `seo-lecteur-froid` : un lecteur qui ne connaît pas le sujet comprend la thèse en 30 secondes.
6. Agent `seo-relecteur` ≥ 85, puis une **relecture indépendante** par un agent qui n'a pas écrit la page, même grille. Sous 85 : corriger, relire, 3 tours au plus (SOP 18).

## 7. Liens retour, indexation, suivi

- **Liens entrants** : 3 à 5 pages existantes et proches par guide, ancre descriptive, dans le corps du texte (`maillage_entrant.py`, plan JSON appliqué après validation).
- **Liens sortants** : le satellite renvoie au pilier et à l'étude, le pilier à la page commerciale, l'étude à la méthode.
- **Indexation** : `indexation.py annoncer` (IndexNow, URL canoniques seulement) et sitemaps (SOP 11). Pas de demande d'indexation manuelle à l'humain.
- **Prompts** : 2 à 4 prompts propres au guide ajoutés au relevé mensuel.
- **J+28** : position, clics, impressions, citation dans les 4 IA, pages lues ; conclusion écrite dans le journal de mesure (`seo-journal-mesure`), puis mise à jour du guide si besoin.
- **Montrer** : lien ou capture de la page publiée au propriétaire, le jour même (règle commune 21 bis).

## Interdits

- Un chiffre hors de `memoire/faits.md`, une étude sans méthode publiée, un graphique sans source.
- Citer ou décrire les sources d'inspiration de la méthode : on écrit la méthode du site, avec ses mots.
- Une capture de tiers sans date ni URL ; une capture qui montre les défauts du site d'un client.
- Publier un satellite sans lien vers son pilier.
