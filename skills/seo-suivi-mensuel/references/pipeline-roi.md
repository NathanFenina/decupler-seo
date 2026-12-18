# Du prompt au chiffre d'affaires : mesurer pour décider

Un projet SEO se juge à ses demandes, pas à ses positions. Cette fiche dit
quoi mesurer, comment, et comment transformer la mesure en action validée.

## 1. Les demandes, de bout en bout

**Événements clés GA4** (noms par défaut de `ga4.py`, remplaçables dans
`mesure.evenements_formulaire`, `mesure.evenements_rdv`,
`mesure.evenements_appel`) :

| Famille | Ce qu'on marque | Nom conseillé |
|---|---|---|
| Formulaire | envoi réussi (page de remerciement ou réponse serveur), pas le clic | `generate_lead` |
| Rendez-vous | réservation confirmée (Calendly : message `calendly.event_scheduled` capté dans GTM, à vérifier dans DebugView) | `rdv` |
| Appel | clic `tel:` et WhatsApp ; appels réels par numéro suivi si le volume le justifie | `click_tel`, `click_whatsapp` |
| Qualité | renvoyée depuis le CRM par Measurement Protocol | `qualify_lead`, `close_convert_lead` |

**Champs cachés du formulaire** : page d'entrée, source et support, client_id
GA4. **Champ visible obligatoire** : « Comment nous avez-vous connus ? »
(Google, ChatGPT ou une autre IA, LinkedIn, recommandation, autre). C'est la
seule trace d'une IA qui ne transmet pas de référent (applications mobiles,
copier-coller d'un nom) : sans lui, l'IA est sous-comptée.

**Le CRM minimal** : `donnees/leads.csv`, une ligne par demande :
`date,page,source,source_declaree,statut,montant,prompt_id`
(statut : lead, qualifie, rdv, devis, signe). Rempli à la main ou exporté ;
`pipeline.py` le joint par page et par prompt.

## 2. Le trafic venu des IA

Canal personnalisé « IA » dans GA4 (Admin › Groupes de canaux), placé
**avant** Referral et Organic, condition « Source correspond à l'expression
régulière » : le motif `REGEX_IA` de `scripts/ga4.py`. Le canal par défaut
« AI Assistant » oublie des assistants et range AI Overviews et AI Mode dans
Organic ; `ga4.py` reclasse chaque session lui-même (familles google, ia,
linkedin, moteurs, direct, autre). Revoir le motif chaque trimestre.

AI Overviews et AI Mode ne se voient pas dans GA4 : ils se lisent dans la
Search Console (rapport IA générative, `gsc.py perf --ia-generative`) :
clics, impressions et CTR par page, sans les requêtes.

## 3. Les segments Search Console (regex RE2)

| Segment | Ce qu'il montre | `gsc.py perf --segment` |
|---|---|---|
| questions | requêtes en forme de question (fr et en) | `questions` |
| longues | 8 mots et plus : le plus proche des prompts conversationnels | `longues` |
| comparatifs | meilleur, comparatif, vs, avis, alternative | `comparatifs` |
| marque / hors-marque | variantes du nom (opportunites.marque, sinon nom et domaine) | `marque`, `hors-marque` |

Une partie des requêtes longues vient des outils de suivi de prompts
eux-mêmes : lire la tendance, pas le chiffre brut. Le hors-marque est le
vrai résultat du SEO ; la marque mesure la notoriété.

## 4. Estimer pour trier

Leads possibles d'une page = volume × CTR attendu × conversion de la page.
Valeur = leads × taux de signature × panier moyen. Réglages dans la config :

```yaml
mesure:
  ga4_propriete: "123456789"
  ctr_attendu: 0.033        # sans AI Overview ; ~0.021 cité dans l'AIO, ~0.009 non cité
  taux_conversion: 0.02     # visite → demande, à recaler sur le réel après 3 mois
  taux_signature: 0.2
  panier_moyen: 4000
```

Être cité dans un AI Overview double environ les clics par impression par
rapport à ne pas l'être : c'est la valeur d'une citation. La conversion du
trafic IA varie selon les sites (plus forte chez certains, plus faible chez
d'autres) : la mesurer, ne pas la supposer.

Priorité d'une action = valeur estimée × probabilité de gain ÷ effort.
L'estimation sert à trier les pages ; le tableau l'affiche toujours à côté du
réel, et on recale les taux quand le réel arrive.

## 5. Quels leviers, dans quel ordre

Par ordre de preuve, pour être cité :
1. **Mentions de la marque hors site** (presse, annuaires du secteur, Reddit,
   YouTube, LinkedIn, avis) : le signal le plus lié à la visibilité IA. Le
   classement des domaines cités du tableau de bord dit où agir.
2. **Preuves chiffrées, citations et sources** dans la page : effet mesuré,
   à l'inverse du bourrage de mots-clés.
3. **Fraîcheur réelle** : les assistants citent des pages plus récentes que
   le top 10 classique.
4. **Comparatifs honnêtes** : l'intention la plus stable d'une réponse à
   l'autre.
5. **Données structurées** : pour les résultats enrichis et la cohérence de
   l'entité ; pas comme levier de citation (aucun gain mesuré).

## 6. Automatiser avec validation

- Une **file de propositions** triée par l'humain vaut mieux qu'une
  approbation de chaque geste : `pipeline.py` produit une action par prompt,
  elles vont dans la page de suivi au statut « proposée ».
- **Niveau de validation selon la réversibilité** : un relevé ou un rapport
  passe seul ; un brief se valide avant la rédaction ; une mise en ligne se
  valide toujours ; un brouillon modifié après validation repasse en
  validation.
- **Retouches de title, meta et liens internes** : jamais en série ni en
  automatique. Sur un site suivi, plus de pertes que de gains ont été
  mesurées à J+28 sur ce type de retouche ; une retouche se propose, pièce
  par pièce, avec une raison chiffrée, puis se juge à J+28 contre des pages
  témoins non modifiées (`gsc.py temoin`).
- Ne pas produire plus de propositions qu'on ne peut en traiter : 5 actions
  par mois et par site, classées par valeur.
