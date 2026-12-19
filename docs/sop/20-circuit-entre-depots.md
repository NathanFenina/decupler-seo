<!-- SOP decupler-seo · source unique : docs/sop/ · le playbook public https://decupler.com/claude-code-seo-os/ en reprend le contenu -->

# SOP 20 · Le circuit entre dépôts : remonter, redescendre

## Critère de réussite

- **Ce qui doit sortir** : un tableau `projet.py circuit` où chaque projet est « ✓ à jour » vers le bas et « ✓ rien » vers le haut, ou une raison écrite pour chaque écart.
- **C'est fini quand** : toute amélioration de méthode trouvée dans un projet est dans decupler-seo (sans nom de client), une nouvelle version est publiée, et chaque projet l'a reçue sur sa branche de travail.
- **Avant de rendre** : l'agent relance `projet.py circuit` et colle le tableau final dans sa réponse.

**Script** : `projet.py` (`circuit`, `remonter`, `sync`, `sync-tous`, `registre`) · `retours.py` · **Skills** : tous

**Objectif** : Une seule version de chaque skill, de chaque SOP et de chaque script. Ce qu'un projet apprend profite à tous ; ce que la méthode gagne arrive partout.

**Quand** : Chaque vendredi, après les routines des projets. Et chaque fois qu'un skill de méthode (`seo-*`, `geo-*`, agents, scripts, SOP) est corrigé dans un projet.

**Dis à Claude** : « Fais tourner le circuit : ce qui doit remonter, ce qui doit redescendre. »

## Ce qui vit où

| Quoi | Où | Comment ça bouge |
|---|---|---|
| Méthode : skills `seo-*` et `geo-*`, agents, scripts, SOP, règles communes | decupler-seo | redescend par `projet.py sync` |
| Méthode copiée dans un projet | `.claude/decupler-seo/` et `.claude/skills/seo-*`, `geo-*` du projet | ne se modifie pas à la main ; une correction remonte |
| Règle propre à un client | skill `projet-*`, `memoire/` du projet | ne remonte jamais telle quelle |
| Règle apprise chez un client et valable pour tous | `memoire/a-remonter.md` du projet | remonte à la main, nettoyée |

## Vers le haut : un projet améliore la méthode

1. **Pendant le travail.** Un retour humain se consigne le jour même : `retours.py ajouter --retour "…" --regle "…" --skill <skill> --portee client|tous`.
   - Skill `projet-*` : la règle s'écrit directement dans le skill du projet.
   - Skill de méthode : la règle part dans `memoire/a-remonter.md`, statut « à remonter ». Le skill du projet n'est pas touché, la synchro l'écraserait.
2. **Un skill de méthode a quand même été modifié dans le projet** (correction urgente) :
   - `python3 .claude/decupler-seo/scripts/projet.py remonter . --simuler` montre ce qui partirait ;
   - `projet.py remonter . <chemin du fichier> --pousser` crée la branche `remontee/<projet>-<date>` dans decupler-seo, avec le jeton de chemin rétabli. Session cloud : attacher decupler-seo en écriture d'abord.
3. **Un skill `projet-*` contient une règle qui vaut pour tous** : la réécrire sans nom, sans domaine, sans chiffre du client, dans le skill de méthode concerné de decupler-seo, puis passer sa ligne de `a-remonter.md` à « remontée le AAAA-MM-JJ ».
4. **Dans decupler-seo** : `python3 scripts/carte_skills.py`, `python3 -m pytest -q`, version (patch pour une règle, minor pour un skill ou une commande), CHANGELOG, commit, push sur main. Une branche `remontee/…` est fusionnée par le workflow « Intégration des remontées » si les tests passent.

## Vers le bas : la méthode arrive dans tous les projets

1. **Voir l'état** : `python3 scripts/projet.py circuit --racine <dossier des clones>` (dans une session cloud, `/home/user`). Sans clones : `projet.py registre` lit les dépôts sur GitHub.
2. **Tout synchroniser d'un coup** : `python3 scripts/projet.py sync-tous --racine <dossier des clones>`. `--simuler` d'abord si un doute.
   - Un projet refuse quand un fichier de méthode y a été modifié : remonter d'abord (étape 2 plus haut), puis relancer.
   - Rien n'est commité : chaque projet a sa branche de travail et ses règles.
3. **Dans chaque projet** : `projet.py completer .` pour les nouveaux fichiers du gabarit, commit « Méthode decupler-seo <version> », push sur la branche de travail. Un dépôt dont la branche principale déploie passe par une PR, puis la fusion.
4. **Sans intervention** : la synchro automatique ouvre une PR chaque lundi dans les projets qui ont le workflow `sync-methode.yml`.

## Montrer ce qui change

Tout changement visible sur le site de l'agence se montre au propriétaire, capture avant/après ou lien direct, dans la réponse du jour (règle commune 21 bis). Le circuit lui-même se résume en une ligne par projet.

## Ce qu'on ne fait pas

- Deux versions d'un même skill : un skill de méthode modifié dans un projet sans remontée.
- Un nom de client, un domaine ou un chiffre client dans decupler-seo (hors `projets.json`).
- Écraser une modification locale avec `sync --forcer` sans l'avoir lue.

## MCP

Aucun. Git et les dépôts attachés à la session suffisent.

## Livrable

Le tableau de `projet.py circuit` avant et après, la version publiée, et pour chaque projet le commit ou la PR de synchronisation.

## Pièges

- Un clone qui ne porte pas le nom du dépôt n'est pas trouvé : `circuit` l'affiche « non cloné ».
- La version embarquée se lit dans `.claude/decupler-seo/VERSION` ; une branche de travail en retard sur la branche principale peut montrer une vieille version : fetch et merge avant de synchroniser.
- Une règle remontée trop tôt, vue une seule fois, encombre tous les projets : `retours.py repetes` dit ce qui revient vraiment.
