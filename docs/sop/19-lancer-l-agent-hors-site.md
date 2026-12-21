<!-- SOP decupler-seo · source unique : docs/sop/ · le playbook public https://decupler.com/claude-code-seo-os/ en reprend le contenu -->

# SOP 19 · Lancer l'agent hors-site (liens et mentions)

## Critère de réussite

- **Ce qui doit sortir** : une carte des sources lues par les IA (`rapports/hors-site-AAAA-MM.md`), une liste de pages visées notées (`recherche/hors-site/cibles.csv`), une accroche écrite pour chaque page « prete », une campagne Instantly **en brouillon**, puis un suivi mensuel des liens et mentions obtenus.
- **C'est fini quand** : chaque ligne de `cibles.csv` a un statut à jour, une campagne par type de cible existe en brouillon (ou est lancée par un humain), `recherche/hors-site/a-completer.csv` est vide ou traité, les réponses de la semaine sont dans le lot du vendredi (`hors_site.py reponses`), et `hors_site.py suivi` a tourné après l'envoi.
- **Avant de rendre** : l'agent vérifie lui-même chaque point ci-dessus et signale en tête de sa réponse ce qui n'est pas tenu.

**Skills** : `seo-netlinking`, `geo-avis-plateformes`, `geo-share-of-model` · **Agent** : `seo-netlinking` · **Script** : `hors_site.py`

**Objectif** : Être présent dans les pages que les IA et Google lisent avant de recommander (comparatifs, classements, annuaires, plateformes d'avis, médias), avec un lien quand c'est possible, une mention sinon. On vise les pages qui comptent, pas un volume de liens.

**Quand** : Chaque mois, après le relevé des prompts (`suivi.py prompts`). Première fois : compter une demi-journée de préparation (boîtes, exclusions, séquence).

**Dis à Claude** : « Lance l'agent hors-site du mois : carte, cibles, qualification, accroches, campagne en brouillon. »

## Qui fait quoi

| Étape | Qui | Geste |
|---|---|---|
| Carte, cibles, qualification, accroches | l'agent | automatique, rien ne sort |
| Création de la campagne | l'agent | **brouillon** dans Instantly, rien ne part |
| Relecture des accroches et lancement | un humain | 15 minutes dans Instantly, bouton « Lancer » |
| Lecture et tri des réponses | l'agent | `hors_site.py reponses` : classe, met à jour `cibles.csv`, brouillon de réponse au lot du vendredi, n'envoie rien |
| Réponses | un humain | relit le brouillon, l'envoie depuis la boîte commune d'Instantly (Unibox) |
| Suivi | l'agent | `hors_site.py suivi`, puis le rapport du mois |

Le lancement reste humain tant que la config ne met pas `autonomie.hors_site: auto`. Le défaut est `proposer`.

## Préparer une fois

1. **Des boîtes d'envoi dédiées, jamais l'adresse principale.** Deux à trois domaines proches du domaine principal (même marque, autre extension ou préfixe), chauffés dans Instantly au moins trois semaines avant le premier envoi, SPF, DKIM et DMARC posés. Les lister dans `hors_site.boites_envoi`. Si une boîte est signalée comme spam, seul ce domaine en souffre.
2. **Un plafond bas.** `hors_site.plafond_jour` à 15 ou 20 messages par boîte et par jour. Au-delà, la délivrabilité baisse et le message ressemble à une campagne de masse.
3. **Une liste d'exclusions.** `recherche/hors-site/exclus.txt` : les domaines à ne jamais contacter (concurrents directs, clients, partenaires, sites déjà refusés). Une ligne par domaine.
4. **Une séquence courte par type de cible.** `recherche/hors-site/sequences/<type>.json` (`liste.json`, `media.json`, `invite.json`, `podcast.json`…), avec repli sur `recherche/hors-site/sequence.json` puis sur la séquence par défaut. Un premier message et une seule relance, 7 jours après (`"delai": 7` sur la relance). Pas de troisième relance. Une campagne Instantly par type : un classement, un média et un podcast n'attendent pas le même message.
   - **Le délai dans Instantly.** Dans l'API v2, `sequences[0].steps[i].delay` est le délai **avant l'e-mail suivant**, en jours (`delay_unit: days`), porté par l'étape précédente (schéma OpenAPI : « The delay value before sending the NEXT email »). Nos fichiers disent l'inverse, plus naturel : `delai` = jours après le message précédent. `hors_site.py` décale d'un cran : le premier message porte `delay: 7`, la relance `delay: 0`. Avant 3.29.0, le premier message portait `delay: 0` : la relance pouvait partir le jour même. Une campagne créée avant 3.29.0 est à vérifier dans Instantly (onglet Séquences) avant lancement.
   - **Les variables** (entre doubles accolades dans la séquence). Instantly remplit `firstName` (prénom du contact, colonne `prenom` de `donnees/prive/contacts-hors-site.csv`), `companyName` (nom du site : `nom_site` dans les variables de la page, jamais le domaine), `accroche`, `page_cible` (l'URL de leur page) et `notre_page` (ou `page` : la page de notre site à pousser). Les autres (`liste`, `titre`, `preuve`, `rubrique`, `episode`…) viennent des variables de la page : `vars={"titre": "…", "nom_site": "…", "notre_page": "…"}` à la fin de la note de `cibles.csv`, ou une colonne `variables` en JSON.
5. **Le cadre légal (France, B2B).** Prospecter une adresse professionnelle sans consentement préalable est admis si le message concerne l'activité de la personne, indique qui écrit et propose de ne plus recevoir de message. Les adresses vont dans `donnees/prive/` (hors dépôt), jamais dans `cibles.csv`. Vérifier la règle à jour sur le site de la CNIL avant la première campagne.

## Étapes du mois

1. **La carte.** `hors_site.py carte --mois AAAA-MM` lit le relevé des prompts : quels sites les IA ont lus, par type (comparatif, annuaire, avis, média, forum, concurrent). Le rapport dit où le client est absent.
2. **Les cibles.** `hors_site.py cibles` en tire les pages à viser, notées (lue par combien de réponses, autorité, chance d'y entrer). Ajouter des requêtes Google avec `--serp "meilleur logiciel X"` pour les pages qui rankent sans être encore lues par les IA.
3. **La qualification.** `hors_site.py qualifier --max 10` lit chaque page : le client y est-il déjà ? Y a-t-il un contact ou un formulaire ? Une page qui liste ses concurrents directs garde une chance faible : on la note, on ne la retire pas.
4. **L'accroche et les variables, écrites après lecture.** Pour chaque page qualifiée, l'agent écrit 70 à 90 mots : ce que la page dit, ce qui lui manque, ce que le client apporte (une donnée, un cas, un critère). Vouvoiement, aucune promesse de lien payant. Il remplit aussi les variables que la séquence du type emploie (`vars={…}` dans la note) et le prénom du contact dans le fichier privé. La ligne passe à « prete » quand l'accroche et le contact sont là ; « a-enrichir » quand il manque encore le contact ou une variable qu'on ne trouvera pas tout de suite ; « payant » quand la page se paie ; « ecartee » quand on ne veut pas y aller (concurrent, page sponsorisée). Ces trois statuts ne sont jamais poussés. Les pages à formulaire d'inscription (annuaires) ne passent pas par Instantly : l'agent prépare le texte, un humain remplit le formulaire.
5. **Les campagnes en brouillon, une par type.** `hors_site.py instantly --campagne "hors-site AAAA-MM liste" --type liste` simule d'abord : leads prêts par type, séquence employée, pages à compléter, pages jamais poussées (payant, ecartee, a-enrichir). **Aucun e-mail ne part avec un trou** : un lead dont une variable de la séquence est vide n'est pas poussé et part dans `recherche/hors-site/a-completer.csv` (domaine, type, variables manquantes ; aucune adresse). Avec `--creer`, la campagne est créée **en brouillon** et les lignes passent à « en_campagne ». Sans `--type`, `--creer` refuse quand les pages prêtes relèvent de séquences différentes. Un contact déjà en campagne, qui a refusé ou qui demande de l'argent ne reçoit pas de nouveau lead. Rien n'est parti.
6. **Le geste humain.** Relire les accroches dans Instantly, retirer ce qui gêne, lancer.
7. **Les réponses, chaque vendredi.** `hors_site.py reponses` lit les e-mails reçus sur les campagnes de la colonne `campagne` (API Instantly v2, `GET emails?campaign_id=…&email_type=received`, en-tête `Authorization: Bearer`, clé `INSTANTLY_API`), sans le message cité en dessous, et classe chaque réponse : **positive**, **prix** (on nous demande de l'argent), **conditions**, **non**, **absence**, **renvoi** (vers quelqu'un d'autre) ou **a_lire**. Il met à jour `cibles.csv` (positive → `accepte`, prix → `payant`, non → `refusee`, conditions, renvoi et a_lire → `repondu`, absence → inchangé ; une page obtenue, refusée ou payante ne bouge plus) et écrit le lot du vendredi `recherche/hors-site/lot-reponses-AAAA-MM-JJ.md` : domaine, classe, statut, ce qu'il faut faire, et un brouillon de réponse pour chaque positive (modèles par type, à remplacer dans `recherche/hors-site/brouillons.json`, signature `hors_site.signature`). **Jamais l'adresse ni le nom** dans le lot : le texte des réponses reste dans `donnees/prive/reponses-hors-site.csv`. Le script n'envoie rien ; un humain relit le brouillon et répond depuis Instantly. Une réponse déjà lue n'est pas relue au passage suivant.
8. **Qui demande de l'argent n'est jamais relancé.** La réponse arrête la séquence dans Instantly (`stop_on_reply`) ; la page passe à « payant » et son contact ne reçoit plus de lead. Un lien payé n'est envisagé que sur décision humaine, et porte alors `rel="sponsored"`.
9. **Le suivi.** Un mois après, `hors_site.py suivi` vérifie les pages : lien obtenu, mention sans lien, rien. Les statuts passent à « obtenue », « refusee » ou « perdue ». Le rapport mensuel compte les présences gagnées et regarde, au relevé suivant, si les IA nomment davantage le client.

## Ce qu'on ne fait pas

- Acheter des liens sur des réseaux de sites ou des plateformes de vente de liens en masse.
- Envoyer depuis l'adresse principale ou la boîte personnelle du dirigeant.
- Relancer plus d'une fois, recontacter une page « refusee », relancer une page « payant ».
- Envoyer un e-mail dont une variable est vide (`firstName` sans prénom, `companyName` remplacé par le domaine).
- Écrire un faux avis, ou demander un avis contre une contrepartie non signalée (voir `geo-avis-plateformes`).
- Lancer une campagne sans relecture humaine tant que l'autonomie est à « proposer ».

**MCP nécessaires** : aucun obligatoire. Clé Instantly (`INSTANTLY_API` ou `INSTANTLY_API_KEY`, ou secret réseau) pour `--creer` et `reponses` ; requêtes SERP DataForSEO pour `cibles --serp`. Firecrawl n'est utile que pour les pages qui bloquent une lecture simple.

**Livrable** : `rapports/hors-site-AAAA-MM.md`, `recherche/hors-site/cibles.csv` à jour, une campagne en brouillon par type, `recherche/hors-site/a-completer.csv`, le lot des réponses du vendredi.

**Pièges** : viser des pages que personne ne lit (le relevé dit lesquelles comptent) ; écrire des accroches génériques (elles se voient et ne reçoivent pas de réponse) ; oublier les exclusions et écrire à un concurrent ; laisser les réponses sans suite.
