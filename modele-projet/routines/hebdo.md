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

## 3 bis. Les notes humaines
Lis les notes de `notes/` étiquetées `#a-traiter` (voir `notes/README.md`) :
chacune devient une action `a-valider` ou `validee` sur la page de suivi, ou
une ligne de `memoire/decisions.md` si c'est une décision. Remplace ensuite
l'étiquette par `#traite` suivie du lien vers ce que tu as créé. Un
`#fait-client` ne va dans `memoire/faits.md` qu'avec sa source et sa date.

## 4. Le premier vendredi du mois, en plus
Le rapport du mois écoulé (skill `seo-cycle`, mode rapport) et les propositions
du mois (`pilotage.py donnees`, `proposer`, `injecter`).
Suivi mensuel (skill `seo-suivi-mensuel`) : `suivi.py positions`, `suivi.py prompts`
(batterie au statut « valide »), puis `suivi.py rapport --mois <AAAA-MM>`, repris
dans le rapport du mois.

## 5. Le bilan de la semaine dans la page
Écris `donnees/semaine.json` puis `pilotage.py mois --fichier donnees/semaine.json` :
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
