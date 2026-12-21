# Hebdo — le vendredi

La seule routine du projet quand il tourne au rythme hebdomadaire. Elle fait
en un passage ce que faisaient la veille, l'optimisation, le contenu et le
rapport. Lis `routines/_commun.md` (mode `hebdo`), puis, dans l'ordre :

## 1. Contrôle du site (lecture seule)
Skill `seo-cycle`, mode veille : `seo_live.py --json`, pages prioritaires,
robots.txt, sitemap. Retour du spam ou page clé cassée → une action
`bloquee` sur la page de suivi (étape 5) et une entrée dans `rapports/a-valider.md`.

## 2. Les chiffres
`gsc.py instantane` puis `journal.py mesurer-tout --auto` : on mesure ce qui a
été fait avant d'en faire plus. Puis `journal.py bilan --ecrire` : les
conclusions entrent dans `memoire/apprentissages.md` et la routine les lit avant
de proposer quoi que ce soit (un type de modification qui « nuit souvent » ici
n'est plus proposé sans raison écrite).

**Le premier vendredi du mois**, en plus : skill `seo-veille-qualite` — relire
jusqu'à 10 pages publiées face à la SERP du moment, les noter sur la grille de
100 points (`veille_qualite.py ajouter`), corriger les plus faibles hors mesure,
puis `veille_qualite.py correler` pour vérifier que la grille prédit les gains.

## 2 bis. L'indexation
`indexation.py auto` (pages du sitemap modifiées dans la semaine), puis
`indexation.py suivre` : les URL annoncées depuis au moins 3 jours, indexées ou
non. Le constat part dans `rapports/a-valider.md`, regroupé par cause : c'est un
humain qui décide. Les URL à demander à la main vont dans le bilan.

## 2 ter. Qualité et apprentissage (SOP 18)

- `relecture.py etat --depuis <vendredi dernier>` : chaque page publiée a une relecture au-dessus
  du seuil ; une page « à remonter » va dans « À décider ».
- `retours.py a-reinjecter` puis `retours.py injecter --tout` ; `retours.py repetes --ecrire`.
- `etat_court.py ecrire --en-cours "…"` en toute fin de routine.

## 3. Les actions validées
Lis la page de suivi ; `pilotage.py etat --statut validee`. Exécute-les, la
remarque du client faisant foi : `marquer --statut en-cours` et republie ;
livrée : `--statut faite --lien <URL>` ; impossible sans quelqu'un :
`--statut bloquee --attend "<qui ou quoi>"`. Les `decision` attendent l'humain.
Rien de validé : le travail automatique que le plan d'`autopilote.py` autorise pour la phase du site (en lancement, aucune retouche de page non jugeable).
Une page neuve ne part jamais sans action validée.

**Porte du barème** sur chaque page neuve, avant le lot (agent `seo-relecteur-bareme`) :
```bash
python3 .claude/decupler-seo/scripts/bareme.py passer <fichier> "<mot-clé>" --challenger <bat|egalite|dessous> \
    --url <url prévue> [--rendu <page.html>] --lot <AAAA-MM-JJ> --html donnees/tableau-de-bord.html
```
Dans l'ordre : `controle_contenu.py --strict`, `humanisation.py` (seuil `relecture.humanisation_max`,
25), `scores_page.py` (SEO 85, les autres 80, `relecture.seuil_seo` et `seuil_notes`), verdict
« bat le top 5 » de `seo-challenger-serp`, chiffres présents dans `memoire/faits.md`. Code 0 : la page
part en brouillon ; 1 : le rédacteur applique les corrections et relance ; 3 : second tour en échec,
la page ne part pas (action `bloquee`, `rapports/a-valider.md`) ; 2 : elle attend une réponse
bloquante. Les questions au propriétaire vont d'elles-mêmes au lot, en questions fermées ; une page
qui peut partir sans la réponse part en brouillon avec la question.

## 3 bis. Les notes humaines
Lis les notes de `notes/` étiquetées `#a-traiter` (voir `notes/README.md`) :
chacune devient une action `a-valider` ou `validee` sur la page de suivi, ou
une ligne de `memoire/decisions.md` si c'est une décision. Remplace ensuite
l'étiquette par `#traite` suivie du lien vers ce que tu as créé. Un
`#fait-client` ne va dans `memoire/faits.md` qu'avec sa source et sa date.

## 3 ter. La formule vendue (SOP 22, seulement si `formule.nom` vaut `performance`)
`python3 .claude/decupler-seo/scripts/formule.py plan` : les gestes de la semaine. Le plafond des
pages neuves est `formule.pages_par_semaine` (il prime sur `cycle.pages_neuves_par_semaine_max`).
- Chaque semaine : `formule.reddit_quora_par_semaine` réponses Reddit ou Quora rédigées
  (`seo-reddit-communautes`), au lot avec `--qui <pilotage.proprietaire>` : il poste depuis son compte.
- Premier vendredi du mois : `formule.articles_invites_par_mois` articles invités (média, angle, plan,
  brouillon), point avis (SOP 21 : état des fiches, réponses prêtes, clients à solliciter, message
  prêt), rappel vidéo et webinaire (3 sujets, 2 webinaires). Mois de `formule.etude_mois` (défaut 1, 4, 7, 10) : l'étude.
- Chaque élément préparé : `formule.py noter --type <page|reddit_quora|article_invite|avis|etude|video>
  --titre "…" --lien <…>` ; quand le propriétaire a posté ou envoyé : même commande, `--statut publie`
  ou `envoye`.
- Rien n'est posté, envoyé ni publié hors du site par la routine. Ce qui ne vaut pas pour le site est
  dans `formule.non_applicable` et ne se fait pas.

## 4. Le premier vendredi du mois, en plus
Le rapport du mois écoulé (skill `seo-cycle`, mode rapport) et les propositions
du mois (`pilotage.py donnees`, `proposer`, `injecter`).
Suivi mensuel (skill `seo-suivi-mensuel`) : `suivi.py positions`, `suivi.py prompts`
(batterie au statut « valide »), puis `suivi.py rapport --mois <AAAA-MM>`, repris
dans le rapport du mois.

## 5. Le bilan de la semaine dans la page
Écris `donnees/semaine.json`, puis, si une formule est active, `formule.py compteur --dans
donnees/semaine.json` (le compteur du pilote entre dans la synthèse du mois), puis
`pilotage.py mois --fichier donnees/semaine.json` :
```json
{"mois": "AAAA-MM",
 "semaine": {"date": "<lundi de la semaine>", "resume": "3 lignes : fait, appris, bloqué",
             "chiffres": {"clics": 0, "impressions": 0}},
 "wins": [{"texte": "un gain mesuré, chiffré", "lien": "preuve"}],
 "contenus": [{"titre": "", "url": "", "statut": "brouillon|publié|mis à jour", "date": "AAAA-MM-JJ", "notion": ""}],
 "reporting": {"clics": 0, "impressions": 0}}
```
Un win est un fait mesuré (position, clics, citation IA, page indexée), jamais
une intention. Chaque point bloquant devient une action `bloquee` qui dit qui
on attend : il apparaît dans « À décider ». Republie la page, puis
`pilotage.py sauvegarder` : la copie `journal/pilotage.json` part dans git.

## 6. Livrer
Journal de run `rapports/runs/<date>-hebdo.md`, commit sur `claude/hebdo-<date>`,
push, PR vers la branche principale. **Ne jamais fusionner soi-même** (les
routines n'ont pas le droit de fusionner sans relecture, et ne posent pas de
question) : la PR devient une action `bloquee` dans « À décider »
(`--attend "relire et fusionner"`, `--lien <PR>`), puis la page est republiée.
Sur un site en mode `depot` (fusionner = publier), c'est la règle de toute façon.
