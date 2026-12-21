<!-- SOP decupler-seo · source unique : docs/sop/ · le playbook public https://decupler.com/claude-code-seo-os/ en reprend le contenu -->

# SOP 22 · La formule Performance, activée par configuration

## Critère de réussite

- **Ce qui doit sortir** : chaque semaine, les pages neuves du rythme réglé (passées à la porte du barème) et les réponses Reddit ou Quora rédigées, au lot de la page de suivi ; chaque mois, les articles invités en brouillon, le point avis (état des fiches, réponses prêtes, clients à solliciter, message prêt), le rappel vidéo et webinaire ; chaque trimestre, l'étude avec ses réponses brutes ; chaque semaine, le compteur du pilote dans le bilan.
- **C'est fini quand** : `formule.py compteur` a tourné et sa ligne est dans la synthèse du mois de la page de suivi, chaque brouillon est au lot avec `--qui <propriétaire>`, chaque élément préparé est noté dans `journal/formule.csv`, et ce qui ne s'applique pas au site est écrit dans `formule.non_applicable`.
- **Avant de rendre** : l'agent vérifie chaque point ci-dessus et signale en tête de sa réponse ce qui n'est pas tenu (et de qui on attend quoi).

**Skills** : `seo-reddit-communautes`, `seo-digital-pr`, `geo-avis-plateformes`, `seo-local`, `geo-guides-piliers`, `geo-declinaison`, `seo-pilotage` · **Agents** : `seo-relecteur-bareme`, `seo-challenger-serp` · **Scripts** : `formule.py`, `bareme.py`, `etude.py`, `pilotage.py`

**Objectif** : appliquer à un site, chaque semaine et sans le recopier à la main, le volume promis par la formule Performance (pages, communautés, articles invités, avis, étude, vidéo), avec une barre de qualité qui ne baisse pas pour tenir le compte. On teste d'abord sur des sites pilotes, puis on l'active chez les clients qui l'achètent.

**Quand** : à chaque routine hebdomadaire (`routines/autopilote.md`, `routines/hebdo.md`), seulement si `formule.nom` vaut `performance` dans `decupler-seo.config.yml`.

**Dis à Claude** : « Active la formule Performance sur ce site : bloc `formule`, gestes de la semaine, compteur dans le bilan. »

## La configuration

```yaml
pilotage:
  proprietaire: "Prénom"            # qui valide le lot, répond aux questions, poste et envoie
formule:
  nom: performance                  # aucune | performance
  pages_par_semaine: 4              # plafond des pages neuves, prime sur cycle et autopilote
  pages_par_mois:                   # vide = pages_par_semaine × 4
  reddit_quora_par_semaine: 2
  communautes: []                   # sous-forums, espaces Quora, forums du secteur
  articles_invites_par_mois: 2
  avis_mensuel: true
  avis_plateformes: []              # vide = plateformes de geo-avis-plateformes selon l'activité
  etude_trimestrielle: true
  etude_mois: []                    # vide = janvier, avril, juillet, octobre
  rappel_video: true
  linkedin: off                     # off | brouillons
  non_applicable: []                # reddit_quora, article_invite, avis, etude, video, linkedin
```

Valeurs prudentes : 4 pages par semaine (environ 16 par mois) tant que la limite d'usage des
sessions n'est pas tranchée ; 6 par semaine donne environ 25 pages par mois, la cible de la
formule. `linkedin: off` laisse LinkedIn dans le circuit habituel du propriétaire ; `brouillons`
met des posts rédigés au lot, jamais publiés par la routine. `formule.py etat` affiche ce que la
routine a lu.

## Qui fait quoi

| Geste | Rythme | La routine | Le propriétaire |
|---|---|---|---|
| Pages neuves | chaque semaine, `pages_par_semaine` au plus | benchmark, rédaction, porte du barème, brouillon au lot | valide le lot |
| Réponses Reddit ou Quora | `reddit_quora_par_semaine` | trouve le fil, lit les règles, rédige la réponse | poste depuis son compte |
| Articles invités | `articles_invites_par_mois`, premier passage du mois | média cible, angle, plan, brouillon complet | envoie le pitch |
| Avis | premier passage du mois | état des fiches, réponses prêtes, clients à solliciter, message prêt | envoie et publie les réponses |
| Étude | `etude_mois` (défaut : janvier, avril, juillet, octobre) | tableaux (`etude.py`), réponses brutes en CSV, chiffres dans `faits.md` | valide la page d'étude |
| Vidéo et webinaire | premier passage du mois | 3 sujets de vidéo, 2 propositions de webinaire | choisit, contacte, tourne |
| Compteur | chaque semaine | `formule.py compteur --dans donnees/semaine.json` | lit le bilan |

La routine ne poste, n'envoie et ne publie jamais rien hors du site (garde-fous
`jamais_poster_communaute_sans_validation` et `jamais_envoyer_email_sans_validation`).

## Chaque semaine

1. **Plan** : `autopilote.py plan` lit la formule. Le plafond des pages neuves devient
   `formule.pages_par_semaine`, et les gestes `formule-…` s'ajoutent au plan (`formule.py plan`
   les montre seuls).
2. **Pages neuves** : prises dans la roadmap validée, mot-clé SMART, top 5 lu (`seo-benchmark`),
   rédaction, `seo-lecteur-froid`, `seo-relecteur`, `seo-challenger-serp`, puis la **porte du
   barème** (agent `seo-relecteur-bareme`, `bareme.py passer`) : contrôle strict, humanisation, six
   notes (SEO 85, les autres 80), verdict « bat le top 5 », chiffres présents dans `faits.md`.
   Deux tours au plus ; au-delà la page ne part pas. Les questions au propriétaire vont au lot ;
   une page qui peut partir sans la réponse part en brouillon avec la question. Une page qui ne
   passe pas ne part pas, même si le compte du mois n'est pas atteint. Chaque page au lot :
   `formule.py noter --type page --titre "<titre>" --lien <aperçu>`.
3. **Communautés** (`seo-reddit-communautes`) : les fils de la semaine où un acheteur pose la
   question à laquelle le site répond (dans `formule.communautes` d'abord). Pour chaque fil : lien,
   pourquoi ce fil, réponse rédigée, utile d'abord, lien vers le site seulement si la page répond
   mieux que la réponse elle-même, règles du forum lues, lien d'intérêt dit quand la règle le
   demande. Au lot, `--qui <propriétaire>`, puis `formule.py noter --type reddit_quora --statut pret`.
   Quand le propriétaire a posté : `--statut publie`.
4. **Compteur** : `formule.py compteur --dans donnees/semaine.json` avant `pilotage.py mois` : la
   ligne « Pilote Performance AAAA-MM : pages neuves 7/16, réponses Reddit ou Quora 4/8… Attend
   <propriétaire> : … » entre dans la synthèse du mois. Un manque dit de qui on attend quoi.

## Le premier passage du mois

5. **Articles invités** (`seo-digital-pr`) : les médias cibles viennent du relevé IA (sites lus
   par les moteurs sur la catégorie) et de `recherche/hors-site/cibles.csv`. Pour chacun : pourquoi
   ce média, angle qu'il n'a pas encore traité, plan, brouillon complet aux règles du média,
   pitch de 5 lignes. Au lot ; le propriétaire envoie. Contenu sponsorisé : signalé comme tel.
6. **Avis** (SOP 21, `geo-avis-plateformes`, `seo-local` pour la fiche Google) : sur
   `formule.avis_plateformes`, le tableau (note, nombre, avis des 90 derniers jours, dernier avis,
   réponses manquantes) dans `rapports/avis-AAAA-MM.md` ; un brouillon de réponse par avis sans
   réponse ; la liste des clients à solliciter ce mois-ci (moments de demande de la SOP 21), par
   leur rôle et sans coordonnées dans le dépôt, avec le message prêt. Le propriétaire envoie.
   Si les plateformes bloquent la lecture automatique, le relevé se fait à la main ou depuis
   l'espace du propriétaire ; le site peut afficher les avis et le badge officiels des
   plateformes (widget fourni par elles), jamais une copie d'avis réécrite.
7. **Vidéo et webinaire** : 3 sujets de vidéo face caméra tirés des questions du mois (requêtes
   Search Console en question, prompts où le site est absent, objections entendues), chacun avec
   titre, promesse en une phrase et la page vers laquelle il renvoie ; 2 propositions de webinaire
   (un client qui a accepté d'être cité, un partenaire complémentaire), sujet, invité par son rôle,
   3 questions. Rien n'est envoyé à un invité.

## Le trimestre

8. **Étude** (mois de `formule.etude_mois`, par défaut janvier, avril, juillet, octobre ; `geo-guides-piliers`, `etude.py`) : sur le relevé
   IA du mois, les tableaux de l'étude, les réponses une à une publiées en CSV à côté des totaux,
   les chiffres consignés dans `memoire/faits.md` avant toute page, la page d'étude en brouillon
   et son plan de diffusion (`seo-digital-pr`).

## Adapter au secteur du site

| Activité | Communautés | Articles invités | Avis |
|---|---|---|---|
| Logiciel SaaS B2B | sous-forums du métier de l'acheteur, Quora | médias du secteur, blogs d'outils voisins | G2, Capterra, Trustpilot, Google |
| Agence, conseil B2B | sous-forums marketing et métier, Quora | médias marketing, blogs de partenaires | Google, Clutch, Sortlist, Trustpilot |
| Service B2B international (implantation, formalités) | sous-forums d'expatriés et d'entrepreneurs du pays, Quora dans chaque langue du site | médias de l'expatriation, chambres de commerce, presse économique du pays | Google, Trustpilot |
| Santé, esthétique, tourisme médical | Quora, forums patients ; jamais de conseil médical, renvoi vers le praticien | médias santé et bien-être, contenu sponsorisé signalé | Google, Trustpilot ; aucune donnée de santé dans le dépôt, accord écrit avant tout témoignage |

Ce qui ne vaut pas pour un site va dans `formule.non_applicable` (avec la raison en commentaire)
et sort du plan comme du compteur : par exemple G2 et Capterra pour un site qui n'est pas un
logiciel, ou Reddit pour un secteur où les sous-forums interdisent toute mention commerciale.

## Ce qu'on ne fait pas

- Poster, envoyer, publier ou répondre à un avis depuis la routine, ou au nom du propriétaire.
- Baisser la barre pour tenir le compte : une page sous le barème ne part pas.
- Une même réponse collée dans plusieurs fils, ou un lien sans réponse utile.
- Acheter ou rédiger un avis, ne solliciter que les clients contents (SOP 21).
- Écrire un chiffre de l'étude ou d'un article invité qui n'est pas dans `memoire/faits.md`.

**MCP nécessaires** : aucun obligatoire. Search Console et le relevé IA pour les sujets ; Firecrawl
pour lire les fils et les fiches publiques.

**Livrable** : le lot de la semaine (pages, réponses, brouillons), `journal/formule.csv`,
`rapports/avis-AAAA-MM.md`, la ligne du compteur dans le bilan du mois.

**Pièges** : un plafond de pages plus haut que ce que la session peut rédiger dans sa limite
d'usage (des pages bâclées, ou une routine qui s'arrête au milieu) ; des réponses de communauté
qui sonnent comme une publicité (le fil les rejette et le compte est banni) ; un compteur qui
compte comme sorti ce que le propriétaire n'a pas encore posté (le compteur les sépare : à lire).
