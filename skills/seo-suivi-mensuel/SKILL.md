---
name: seo-suivi-mensuel
description: >
  Suivi mensuel d'un projet, du prompt au lead : positions réelles des
  mots-clés de la cartographie, présence sur 10 à 30 prompts validés (essais
  répétés, fan-out observé), puis chaîne prompt → mots-clés → cluster → page
  → leads GA4 et CRM → valeur. Déclencher sur « suivi mensuel », « rank
  tracking », « est-ce qu'on remonte », « prompts à suivre », « leads par
  page », « ROI SEO ».
---

# Suivi mensuel — positions et prompts

Deux questions, chaque mois, avec la même liste : **remonte-t-on sur Google
sur les mots-clés qui comptent ?** et **les IA nous citent-elles sur les
questions qui comptent ?** Script : `scripts/suivi.py`.


**Sans projet configuré, sans données ni accès** (dossier vide, pas de
Search Console, pas d'outil web) : ne vous arrêtez pas sur une question.
Livrez tout de suite ce qui ne dépend pas des données — la méthode appliquée
au cas, un exemple rempli, le livrable type avec des emplacements
`[à compléter : …]` — puis, en fin de réponse, la liste de ce qu'il faut
fournir pour la version chiffrée. Aucun chiffre inventé.

## Ce qui le distingue de cartographie.py mensuel

| | `cartographie.py mensuel` | `suivi.py` |
|---|---|---|
| Source des positions | Search Console (position moyenne du mois) | Google en direct (DataForSEO) le jour du relevé |
| Fonctionne sans accès GSC | non | oui |
| Dit quelle page ranke et qui est devant | page du site seulement | oui, + concurrent devant + AI Overview |
| Prompts | le prompt principal de chaque page | une batterie validée par le client (noms, thèmes, agence, haut de funnel) |

Les deux se complètent : lancer les deux le premier du mois.

## 1. Proposer, puis faire valider la batterie

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/suivi.py" proposer
```
Ajoute à `recherche/prompts-suivi.csv` les prompts principaux de la
cartographie au statut `propose`. Compléter à la main pour couvrir **tout le
funnel**, par thème prioritaire :

- **BOFU nom** : « Comment faire venir [intervenant / produit phare] … ? » — ce
  qui marche déjà, à défendre ;
- **BOFU offre** : « Combien coûte… », « Comment réserver… », « Quelle agence… » ;
- **MOFU** : « Quel [catégorie] sur [thème] pour [contexte] ? », « Quels sont les meilleurs… » ;
- **TOFU** : le problème de l'acheteur, sans vocabulaire de vendeur.

**10 au minimum** (plancher vérifié par `pipeline.py verifier`), 20 à 30
conseillés pour lisser le bruit, environ 40 % BOFU, 35 % MOFU, 25 % TOFU,
chacun écrit pour un persona et une intention. Jamais le nom de la marque.
Chaque prompt porte sa `page_cible`, son `mot_cle` et son `cluster`
(`pipeline.py relier` les propose depuis la cartographie, l'humain valide). Le client valide ligne par
ligne (`statut` → `valide` / `refuse`) — dans la page de suivi ou l'artifact
du projet. **On ajoute, on ne retire jamais** : un prompt refusé garde sa
ligne pour ne pas revenir.

## 2. Relever

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/suivi.py" positions            # ~0,002 $ / mot-clé
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/suivi.py" prompts --repetitions 3   # prompts « valide », 3 essais
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/suivi.py" prompts --tout       # relevé de référence avant validation
```
Annoncer le coût avant (nombre de mots-clés, prompts × moteurs × essais).
Un seul essai par prompt est du bruit : le rang change presque à chaque
appel, le **taux de présence** est stable. On pilote au niveau du cluster et
du site, jamais sur un prompt isolé. Les requêtes que ChatGPT, Gemini et
Claude lancent eux-mêmes sont gardées (`requetes_web`) : c'est le fan-out
réel, la matière du reverse engineering. Relancer le
même mois remplace ses lignes ; l'historique est dans
`donnees/suivi-positions.csv` et `donnees/suivi-prompts.csv`.

## 3. Lire et décider

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/suivi.py" rapport --mois AAAA-MM
```
→ `rapports/suivi-AAAA-MM.md` (et `.json`), repris dans le rapport mensuel.

| Constat | Suite |
|---|---|
| « autre page » ranke sur le mot-clé | cannibalisation : `seo-cartographie`, consolider |
| Position stable hors top 10 depuis 2 mois | contenu insuffisant : `seo-brief` variante optimisation |
| Top 3 Google, prompt absent des IA | réponse directe, FAQ, données citables : `geo-citation-tracker` |
| Toujours le même concurrent devant | `seo-competitor-gap` ciblé sur ce domaine |
| AI Overview apparu | page à rendre citable en priorité, mesurer le CTR |
| Prompt perdu sur un moteur | lire les sources citées à la place : où publier |

## 4. Du prompt au lead : la chaîne complète

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ga4.py" mensuel --mois AAAA-MM       # formulaires, RDV, appels par page × source
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gsc.py" segments --mois AAAA-MM      # questions, requêtes longues, marque, IA générative
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pipeline.py" verifier --mois AAAA-MM # ce qui manque, sans rien inventer
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pipeline.py" tableau --mois AAAA-MM  # CSV + JSON + tableau de bord HTML
```

Chaque prompt validé devient une ligne : fan-out (observé, saisi ou
secondaires de la cartographie) → mot-clé principal et secondaires →
cluster → page → présence et citation par moteur → concurrents et sources
citées → leads estimés → leads réels (GA4 et `donnees/leads.csv`) →
signés et chiffre d'affaires → **une action du mois**, choisie par règle
(page manquante, absent partout, nommé sans être source, présence instable,
visible sans demande, tenir). Le tableau de bord HTML se publie en
artifact (skill `seo-dashboard`) ; les actions vont en proposition dans la
page de suivi (`seo-pilotage`), jamais exécutées sans validation.

Mesure des leads, regex, formule d'estimation, file de validation :
`references/pipeline-roi.md`.

## Garde-fous

- Un LLM est non déterministe : une case qui bascule une fois n'est pas une
  tendance. Conclure sur deux mois consécutifs ou plusieurs prompts du même thème.
- Ne jamais présenter une estimation comme une mesure : un prompt non relevé
  s'affiche « à mesurer ».
