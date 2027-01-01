# Règles communes à tous les projets

Nées de corrections humaines sur de vrais projets, retirées de tout nom de client. Elles
s'appliquent partout, avant les préférences de style, sauf décision contraire écrite dans
`memoire/decisions.md` du projet. Chaque skill de rédaction, de page et de relecture les lit ;
`controle_contenu.py`, `humanisation.py`, `copywriting.py` et `scores_page.py` en vérifient une
partie. Une règle nouvelle entre ici par une remontée (`projet.py remonter`), avec sa date.

## Écriture

1. **Zéro tiret cadratin (—) ni demi-cadratin (–) de ponctuation.** Virgule, deux-points,
   parenthèses ou point.
2. **Un fait consigné s'écrit comme un fait.** Pas de formule d'attribution ni de précaution
   (« selon le fondateur », « d'après X, qui suit le compte », « sans capture publiée », bloc
   « ce que ces chiffres ne disent pas »). Si le fait n'est pas dans `memoire/faits.md`, on ne
   l'écrit pas.
3. **Ne jamais annoncer ce qu'on tait** : ni « non publié », ni « on ne publie pas », ni « nom
   non communiqué ». On écrit ce qu'on sait.
4. **Pas de formule de franchise** : « je te le dis », « autant le dire », « soyons honnêtes ».
5. **Vendre en positif** : une limite s'écrit comme une condition, pas comme l'argument. Pas de
   section défensive ou hors sujet (« pourquoi nous refusons… », « pourquoi attendre 6 mois »).
6. **Une section sert une décision du lecteur** (faire, payer, attendre, éviter) ; sinon elle sort.
7. **L'adresse du lecteur (tu ou vous) est celle de `memoire/marque.md`**, partout, y compris
   dans les menus, boutons, FAQ et légendes.

## Preuves et cas clients

8. **Aucun chiffre hors de `memoire/faits.md`**, aucune preuve inventée (témoignage, logo,
   compteur, certification, statut de partenaire).
9. **Études de cas sans date de mission ni de relevé** : durées relatives (« sur 3 mois », « le
   trimestre suivant »). Pas de frise de dates.
10. **Jamais d'audit public du site d'un client** dans son étude de cas : on montre la méthode et
    les résultats, pas ses défauts.
11. **Captures de tiers** : noms et numéros des autres entreprises floutés.
12. **Unités des outils** : les CPC de DataForSEO sont en dollars US ; une conversion en euros
    cite le taux et sa date.

## Images

13. **Une image générée n'est jamais présentée comme une scène réelle**, un client ou un lieu
    réel ; jamais de fausse capture, de faux tableau de bord ni de courbe de résultat dans une
    image générée.
14. **Une page sans matière visuelle réelle est une page plate** : captures, logos d'outils et de
    clients réels, schémas, exemples. Chaque image porte `alt`, `width` et `height`.

## Pages et contenus

15. **Avant chaque page** : SERP et top 5 lus en entier (`seo-benchmark`), mot-clé SMART (volume
    et difficulté relevés et datés, intention lue, aucune cannibalisation), au moins 3 éléments
    d'information gain, et 6 notes sur 100 (`scores_page.py` : SEO 85, AI Search, rédaction,
    conversion, UX, design 80).
16. **Relecture notée avant publication** : d'abord l'agent `seo-lecteur-froid` (sans aucun contexte :
    où un inconnu décroche, ce qu'il ne comprend pas ou ne croit pas), corrigé ; puis `seo-relecteur`
    (barème sur 100), et face à
    la SERP par `seo-challenger-serp` pour une page neuve ou une refonte. Sous le seuil (85 par
    défaut), on corrige et on relit, 3 tours au plus ; au-delà, la page remonte à l'humain avec ses
    points bloquants. Chaque tour est inscrit (`relecture.py noter`), et rien ne part tant que
    `relecture.py verifier` ne rend pas 0. Enfin, la **porte du barème** (agent `seo-relecteur-bareme`, `bareme.py
    passer`, remontée du 21/12/2026) : contrôle strict, humanisation, six notes, « bat le top 5 »,
    chiffres dans `faits.md` ; 2 tours au plus, puis la page ne part pas. Ce que la machine ne peut
    pas trancher devient une question fermée au propriétaire, dans le lot, jamais dans le chat.
17. **Ressources contre e-mail** : le fichier (ZIP, PDF) ne part qu'après l'e-mail ; le texte de
    la page reste lisible par Google, aucune adresse de fichier en clair.

## Pilotage

18. **Une seule validation par semaine** : le lot de la page de suivi ; rien de neuf ne part sans
    validation, le niveau automatique part seul et se journalise.
19. **Chaque retour humain s'écrit le jour même** dans `memoire/retours.md` (`retours.py
    ajouter`), puis dans le skill concerné, section « Règles apprises » datée : skill `projet-*`
    s'il ne vaut que pour ce client, remontée ici (`projet.py remonter`) s'il vaut pour tous.
20. **Indexation** : IndexNow, sitemaps et maillage ; ne jamais demander à l'humain des demandes
    d'indexation manuelles.
21. **Réponses de fin de tâche** : une seule liste numérotée, pour qu'on puisse répondre point par
    point.
21 bis. **Tout changement visible sur le site de l'agence se montre au propriétaire** (remontée du
    19/12/2026) : capture avant/après ou lien direct vers la page en ligne, dans la réponse de fin de
    tâche, le jour même. Une page publiée, un bloc modifié, une méta changée : on montre, on ne se
    contente pas de dire que c'est fait. Pour les sites clients, la même règle vaut avec le client
    quand `memoire/decisions.md` le demande.

## Apprendre et garder la mémoire courte

22. **Mesurer avant de conclure** : aucune conclusion sur une page avant J+28 (`journal.py
    en-mesure`), et aucune autre retouche sur elle d'ici là. Un type de modification devient une
    règle du site après 3 mesures jugeables du même type (`journal.py bilan --ecrire`) ; une
    règle de méthode, quand elle se vérifie sur au moins deux sites.
23. **Un retour vu deux fois est une règle** : la même correction relevée deux fois (retours,
    relectures, carnet) s'écrit dans le skill (`retours.py repetes --ecrire`) et ne se redemande
    plus. Trois fois la même tâche à la main : un script ou un agent la prend.
24. **Rien ne vit que dans le chat** : tout ce qui est produit (note, retour, décision, brief,
    page) va dans un fichier versionné du projet. L'état du projet tient dans `memoire/etat.md`,
    réécrit en fin de session (`etat_court.py ecrire`) : on remplace l'état, on n'empile pas.
    Un chiffre sans source n'est ni écrit ni publié ; dans `memoire/faits.md`, il porte « à
    confirmer ».

## Sources, liaisons et relecture (remontées du 14/12/2026)

25. **Une source officielle se cite mot pour mot depuis `memoire/faits.md`** : la citation garde
    ses restrictions et sa modalité (« peut », « seulement », « dans tel pays ») ; une paraphrase
    n'ajoute rien à la source (ni cause, ni « historique ») ; une traduction se vérifie sur
    l'original ; un calcul de dates se fait et se consigne avant d'être écrit ; un agrégat nomme
    sa base. Une rumeur (source anonyme, annonce d'un tiers) s'écrit au conditionnel avec sa
    source, dans le titre comme dans la FAQ ; une règle d'un régulateur garde son pays dans
    chaque résumé (meta, chapô, réponse courte, encadré).
26. **Deux faits côte à côte ne font pas une cause** : « or », « justement », « donc » ne relient
    que ce que la source relie.
27. **Sous un H2 en question, la première phrase y répond** ; la méthode ou le nombre d'étapes
    viennent après.
28. **Une correction se cherche dans tout le fichier** : corps, FAQ, JSON-LD, encadré de synthèse,
    title et meta. Une paire de réécriture automatique se relit comme une page : elle peut créer
    le tic qu'elle retire.
29. **Phrases bateaux et fréquences sans donnée, bloquantes** : « C'est là que », « Pour
    conclure », « En résumé, », « Dans cet article », « à l'ère de », « paysage numérique », « en
    constante évolution », « booster », « révolutionner », « force est de constater », « il faut
    savoir que », « il est essentiel de », « presque toujours », « le cas le plus fréquent », « la
    plupart des entreprises », « justement », « Or » en tête de phrase ; « X n'est pas Y. C'est Z »
    se réécrit en disant Z.
30. **Relevé maison** : jamais de « ça a marché » sans comparaison ni base nommée.
31. **Article de blog** : dates publiée et mise à jour identiques à `datePublished` et
    `dateModified`, temps de lecture, sommaire numéroté, réponse courte sous le chapô, tableaux
    légendés et sourcés, section « Sources » datée, encadré auteur.
32. **Page d'un outil maison** : ce que l'outil rend vient d'un vrai rapport lu et consigné ;
    avant de retenir un mot-clé de marque, lire sa SERP (une autre intention peut l'occuper) ; des
    parts rapportées à un maximum théorique ne s'additionnent pas.

## Technique (remontées du 14/12/2026)

33. **Image de partage (og:image)** : sans image mise en avant, Yoast prend la première image du
    contenu (souvent une photo d'avis ou un logo). Ne pas corriger en posant une image mise en
    avant si le thème l'affiche en tête de page : filtrer `wpseo_frontend_presentation` dans un
    plugin testé, avec une image par défaut. Après un changement d'image mise en avant par l'API,
    un second enregistrement reconstruit l'indexable de Yoast.
34. **N'annoncer à IndexNow que des URL canoniques** : jamais `?p=`, `?page_id=`, `preview` ni
    `post_type` (`indexation.py annoncer` les refuse). Une ancienne URL redirigée encore indexée
    se fait revisiter par un sitemap temporaire de ces URL, envoyé une fois, retiré quand elles
    sortent de l'index.
35. **Schéma SVG** : mesurer les libellés (getBBox contre viewBox) avant publication.

## Sources et mesure (remontées du 25/12/2026)

36. **Une borne de fourchette se relit en direct avant le challenger** : chaque source qui porte
    un minimum ou un maximum affiché (grille de prix, barème, tarif d'un tiers) est relue le jour
    où la page passe `seo-challenger-serp` ; un relevé plus ancien ne suffit pas. Une borne qui a
    changé se corrige dans `memoire/faits.md`, puis partout où elle sert (règle 28).
37. **Une comparaison d'une année sur l'autre nomme les mises à jour Google des deux fenêtres** :
    `maj_google.py periode` sur la période étudiée et sur la période témoin (`seo-traffic-drop`).

## Sûreté et sources (remontées du 01/01/2027)

38. **Un site hors ligne ne reçoit ni page ni annonce** : accueil, `robots.txt` ou sitemap en 402
    ou 5xx au contrôle du site, c'est zéro mise en ligne, zéro IndexNow, zéro sitemap soumis ;
    alerte au propriétaire et action « bloquée » (`routines/autopilote.md`, § 1).
39. **Un chiffre sans source se cherche avant de se retirer** : une source primaire trouvée, il
    reste avec elle ; sinon il sort. Une statistique « virale » se vérifie dans l'étude qu'elle
    cite : souvent elle n'y est pas. Sur un site WordPress avec Elementor, la correction vaut pour
    `_elementor_data` autant que pour `content`, puis la page servie se relit.
40. **Aucune donnée du projet dans une requête sortante** : ni e-mail, ni nom de client, ni clé
    dans un en-tête `User-Agent`, une URL ou un corps envoyés à un service tiers (Wikidata, API
    publiques) ; un client HTTP s'y présente sous un nom générique.
