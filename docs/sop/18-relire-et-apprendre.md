<!-- SOP decupler-seo · source unique : docs/sop/ · le playbook public https://decupler.com/claude-code-seo-os/ en reprend le contenu -->

# SOP 18 · Relire, apprendre, garder la mémoire courte

## Critère de réussite

- **Ce qui doit sortir** : pour chaque page, une ligne de relecture par tour dans `journal/relectures.csv` ; chaque retour humain dans `memoire/retours.md` puis dans un skill ; les règles tirées des mesures J+28 dans `memoire/apprentissages.md` ; `memoire/etat.md` réécrit.
- **C'est fini quand** : `relecture.py verifier` rend 0 pour chaque page publiée, `retours.py a-reinjecter` et `retours.py repetes` ne rendent rien, `journal.py bilan --ecrire` a tourné cette semaine, et `etat_court.py verifier` rend 0.
- **Avant de rendre** : l'agent vérifie lui-même chaque point ci-dessus et signale en tête de sa réponse ce qui n'est pas tenu.

**Skills** : `seo-journal-mesure`, `seo-cycle` · **Agents** : `seo-relecteur`, `seo-challenger-serp` · **Commande** : `/seo-maj` pour remonter une règle

**Objectif** : Qu'aucune page ne parte sous le seuil, qu'aucune correction humaine ne soit demandée deux fois, et que chaque résultat mesuré change la façon de travailler.

**Quand** : À chaque page neuve ou réécrite (relecture), à chaque correction humaine (retours), chaque semaine (mesures, état).

**Dis à Claude** : « Relis cette page jusqu'au seuil, puis écris ce que tu as appris. »

## Étapes

1. **Relire et noter.** L'agent `seo-relecteur` lit la page (et `seo-challenger-serp` pour une page neuve ou une refonte), rend une note sur 100 selon son barème et les points bloquants. La session l'inscrit : `relecture.py noter --page <page> --axes "verite=..,structure=..,concret=..,fluidite=..,voix=..,ton=.." --corrections "…"`.
2. **Boucler jusqu'au seuil.** Sous le seuil (85 par défaut, `relecture.seuil`), la session applique les corrections, relance la relecture et inscrit le tour suivant. Au troisième tour encore sous le seuil, le script écrit la page dans `rapports/a-valider.md` avec ses points bloquants : elle ne part pas.
3. **Publier seulement sur feu vert.** `relecture.py verifier --page <page>` rend 0 : la page peut suivre son niveau d'autonomie (brouillon, PR, publication).
4. **Écrire chaque retour humain le jour même.** `retours.py ajouter --retour "<ses mots>" --regle "<la règle>" --skill <projet-… ou seo-…> --portee client|tous --injecter`. Règle propre au client : elle entre dans le skill `projet-*` (section « Règles apprises », datée). Règle pour tous : elle part dans `memoire/a-remonter.md`, puis `projet.py remonter`.
5. **Un retour vu deux fois devient une règle.** `retours.py repetes` croise les retours, les corrections des relectures et le carnet de rédaction ; avec `--ecrire`, chaque répétition est écrite dans le skill et ne se redemande plus.
6. **Apprendre des résultats, pas avant J+28.** Chaque semaine, `journal.py mesurer-tout --auto` puis `journal.py bilan --ecrire` : un type de modification mesuré au moins 3 fois devient une règle par skill (bloc « Règles par skill » de `memoire/apprentissages.md`, et skill projet de `apprentissage.skill_projet`). Avant J+28 (`journal.py en-mesure --url …` rend 1), aucune conclusion et aucune autre retouche sur la page.
7. **Mémoire courte.** En fin de session : `etat_court.py ecrire --en-cours "…|…"`. L'état est remplacé, jamais empilé ; l'historique vit dans git et `memoire/decisions.md`.

**MCP nécessaires** : aucun (Search Console pour la mesure à J+28).

**Livrable** : `journal/relectures.csv`, `memoire/retours.md`, les sections « Règles apprises » des skills, `memoire/apprentissages.md`, `memoire/etat.md`.

## Pièges

- Noter sans inscrire : la note n'existe que dans le chat et la boucle ne se contrôle pas.
- Recompter les tours d'une page déjà publiée : un cycle recommence après chaque sortie « publiable ».
- Écrire une règle de méthode dans un skill `seo-*` d'un projet : la synchro l'écrase. Elle se remonte.
- Conclure sur une page en mesure, ou sur un seul cas : une mesure est du bruit, trois font une règle.
