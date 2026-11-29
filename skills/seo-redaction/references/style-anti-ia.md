# Style : ne pas écrire comme une IA

Détail du skill `seo-redaction`, section « Le style ». Le style du client
(`memoire/style.md`, skills `projet-*`) prime sur ces règles génériques.

## Les 10 règles anti-détection

1. **Varier la structure des phrases** : pas trois phrases sujet-verbe-
   complément d'affilée.
2. **Injecter du vécu** : une micro-anecdote, un cas daté, une erreur
   constatée sur le terrain.
3. **Alterner très court et long** : une phrase de 5 à 8 mots après une
   phrase développée. Ça casse le rythme mécanique.
4. **Bannir les tournures de notice** : « elle permet de… », « cette méthode
   propose de… », « il est important de… ». Dites ce que la chose fait.
5. **Des tournures orales, dosées** : « Concrètement ? », « Et c'est là que
   ça coince. » Une ou deux par section, pas plus.
6. **Des mots simples pour les émotions** : « inquiet », « soulagé », pas
   « en proie à une appréhension ».
7. **Remplacer l'énumération didactique** par une image ou un exemple
   quand trois puces abstraites disent moins qu'un cas concret. Le texte
   prévoit sa **matière réelle** (au moins trois éléments : un avant /
   après rédigé pour la page, une capture d'un résultat sourcé, les logos
   des outils qu'il cite, un schéma tiré d'un chiffre de la source des
   faits) : `seo-design-pages`, `references/matiere-reelle.md`.
8. **Poser des questions ouvertes au lecteur** : « Combien de devis avez-vous
   comparés ? »
9. **Accepter la phrase incomplète** : « Résultat : deux semaines perdues. »
10. **La reformulation en écho** : reprendre une idée clé avec d'autres
    mots (« Autrement dit : … ») pour l'ancrer.

Les scores des détecteurs d'IA sont **indicatifs seulement** : ces outils
se trompent dans les deux sens. On vise un texte qu'un lecteur du métier
signerait, pas un score.

## Interdits éditoriaux

| ❌ À proscrire | ✅ À la place |
|----------------|---------------|
| Conditionnel de distance : « cela pourrait permettre » | L'indicatif : « cela permet », ou la condition explicite |
| Tournure impersonnelle : « on peut considérer que » | Une position assumée, avec sa raison |
| « Il est important de noter que » | Notez-le, sans l'annoncer |
| Introduction théorique, définition de dictionnaire | Une situation concrète du lecteur |
| « Dans le monde d'aujourd'hui » | Entrez dans le sujet |
| « Que vous soyez X ou Y, … » | Parlez à une personne précise |
| « [Marque] vous propose… » en ouverture | Le problème du lecteur d'abord |
| Conclusion moralisatrice, « En conclusion, il apparaît que » | La prochaine action |
| Anglicisme gratuit (« process », « insights ») | Le mot français, sauf terme métier établi |
| « plonger », « exploiter tout le potentiel », « révolutionner » | Des verbes ordinaires |
| Trois adjectifs par nom | Un, ou aucun |
| Une liste à puces toutes les 200 mots | Des listes quand il y a une liste |

`controle_contenu.py` bloque déjà les tics les plus fréquents ; les
expressions propres au projet vont dans `regles.interdits`.

