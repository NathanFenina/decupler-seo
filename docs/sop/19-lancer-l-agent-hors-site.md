<!-- SOP decupler-seo · source unique : docs/sop/ · le playbook public https://decupler.com/claude-code-seo-os/ en reprend le contenu -->

# SOP 19 · Lancer l'agent hors-site (liens et mentions)

## Critère de réussite

- **Ce qui doit sortir** : une carte des sources lues par les IA (`rapports/hors-site-AAAA-MM.md`), une liste de pages visées notées (`recherche/hors-site/cibles.csv`), une accroche écrite pour chaque page « prete », une campagne Instantly **en brouillon**, puis un suivi mensuel des liens et mentions obtenus.
- **C'est fini quand** : chaque ligne de `cibles.csv` a un statut à jour, la campagne du mois existe en brouillon (ou est lancée par un humain), et `hors_site.py suivi` a tourné après l'envoi.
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
| Réponses | un humain | boîte de réception commune d'Instantly (Unibox) |
| Suivi | l'agent | `hors_site.py suivi`, puis le rapport du mois |

Le lancement reste humain tant que la config ne met pas `autonomie.hors_site: auto`. Le défaut est `proposer`.

## Préparer une fois

1. **Des boîtes d'envoi dédiées, jamais l'adresse principale.** Deux à trois domaines proches du domaine principal (même marque, autre extension ou préfixe), chauffés dans Instantly au moins trois semaines avant le premier envoi, SPF, DKIM et DMARC posés. Les lister dans `hors_site.boites_envoi`. Si une boîte est signalée comme spam, seul ce domaine en souffre.
2. **Un plafond bas.** `hors_site.plafond_jour` à 15 ou 20 messages par boîte et par jour. Au-delà, la délivrabilité baisse et le message ressemble à une campagne de masse.
3. **Une liste d'exclusions.** `recherche/hors-site/exclus.txt` : les domaines à ne jamais contacter (concurrents directs, clients, partenaires, sites déjà refusés). Une ligne par domaine.
4. **Une séquence courte.** `recherche/hors-site/sequence.json` : un premier message et une seule relance à J+5. Pas de troisième relance.
5. **Le cadre légal (France, B2B).** Prospecter une adresse professionnelle sans consentement préalable est admis si le message concerne l'activité de la personne, indique qui écrit et propose de ne plus recevoir de message. Les adresses vont dans `donnees/prive/` (hors dépôt), jamais dans `cibles.csv`. Vérifier la règle à jour sur le site de la CNIL avant la première campagne.

## Étapes du mois

1. **La carte.** `hors_site.py carte --mois AAAA-MM` lit le relevé des prompts : quels sites les IA ont lus, par type (comparatif, annuaire, avis, média, forum, concurrent). Le rapport dit où le client est absent.
2. **Les cibles.** `hors_site.py cibles` en tire les pages à viser, notées (lue par combien de réponses, autorité, chance d'y entrer). Ajouter des requêtes Google avec `--serp "meilleur logiciel X"` pour les pages qui rankent sans être encore lues par les IA.
3. **La qualification.** `hors_site.py qualifier --max 10` lit chaque page : le client y est-il déjà ? Y a-t-il un contact ou un formulaire ? Une page qui liste ses concurrents directs garde une chance faible : on la note, on ne la retire pas.
4. **L'accroche, écrite après lecture.** Pour chaque page qualifiée, l'agent écrit 70 à 90 mots : ce que la page dit, ce qui lui manque, ce que le client apporte (une donnée, un cas, un critère). Vouvoiement, aucune promesse de lien payant. La ligne passe à « prete » quand l'accroche et le contact sont là. Les pages à formulaire d'inscription (annuaires) ne passent pas par Instantly : l'agent prépare le texte, un humain remplit le formulaire.
5. **La campagne en brouillon.** `hors_site.py instantly --campagne "hors-site AAAA-MM"` simule d'abord (liste des pages et des accroches). Avec `--creer`, la campagne est créée **en brouillon** et les lignes passent à « en_campagne ». Rien n'est parti.
6. **Le geste humain.** Relire les accroches dans Instantly, retirer ce qui gêne, lancer. Les réponses arrivent dans la boîte commune : y répondre dans la journée.
7. **Le suivi.** Un mois après, `hors_site.py suivi` vérifie les pages : lien obtenu, mention sans lien, rien. Les statuts passent à « obtenue », « refusee » ou « perdue ». Le rapport mensuel compte les présences gagnées et regarde, au relevé suivant, si les IA nomment davantage le client.

## Ce qu'on ne fait pas

- Acheter des liens sur des réseaux de sites ou des plateformes de vente de liens en masse.
- Envoyer depuis l'adresse principale ou la boîte personnelle du dirigeant.
- Relancer plus d'une fois, ou recontacter une page « refusee ».
- Écrire un faux avis, ou demander un avis contre une contrepartie non signalée (voir `geo-avis-plateformes`).
- Lancer une campagne sans relecture humaine tant que l'autonomie est à « proposer ».

**MCP nécessaires** : aucun obligatoire. Clé Instantly (variable d'environnement ou secret réseau) pour `--creer` ; requêtes SERP DataForSEO pour `cibles --serp`. Firecrawl n'est utile que pour les pages qui bloquent une lecture simple.

**Livrable** : `rapports/hors-site-AAAA-MM.md`, `recherche/hors-site/cibles.csv` à jour, une campagne en brouillon.

**Pièges** : viser des pages que personne ne lit (le relevé dit lesquelles comptent) ; écrire des accroches génériques (elles se voient et ne reçoivent pas de réponse) ; oublier les exclusions et écrire à un concurrent ; laisser les réponses sans suite.
