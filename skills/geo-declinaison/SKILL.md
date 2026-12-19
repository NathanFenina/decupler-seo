---
name: geo-declinaison
description: >
  Transforme une prise de parole (vidéo face caméra, webinaire, newsletter, entretien) en 15 à 25 contenus : page du site, FAQ, posts LinkedIn, version web de la newsletter, formats courts, script YouTube. Déclencher sur « décline cette vidéo », « version web de la newsletter », « script face caméra ».
---

# Déclinaison : une prise de parole, vingt contenus

## Critère de réussite

- **Ce qui doit sortir** : la fiche de matière (`matiere.py ajouter`), le plan de déclinaison (tableau contenu, canal, date, page liée) et les brouillons de chaque contenu, tous reliés à la même source.
- **C'est fini quand** : chaque contenu a un angle propre, sans copier-coller entre canaux ; chaque chiffre est dans `memoire/faits.md` ; la version web est une page indexable avec sa date ; les brouillons LinkedIn et les e-mails restent des brouillons ; `relecture.py verifier --page <page>` rend 0 pour la page du site.
- **Avant de rendre** : je vérifie moi-même chaque point ci-dessus. Un point non tenu, je le corrige ou je le signale en tête de ma réponse, je ne le tais pas.

Pourquoi : les moteurs IA lisent beaucoup YouTube, LinkedIn et les médias. Une
prise de parole du fondateur est la matière la plus rare, celle qu'aucun
concurrent ne peut copier. La transcription nourrit le site. Le site, lui,
garde la version de référence, datée et balisée.

## 1. Avant la prise de parole (vidéo face caméra)

1. **Sujet** : un prompt principal de `memoire/cartographie.csv` (MOFU ou BOFU), avec ses sous-recherches relevées (`suivi-prompts.csv`, colonne `requetes_web`). La vidéo répond à la question de l'acheteur, pas au mot-clé.
2. **Script en 6 temps** (8 à 15 minutes) :
   - la réponse en 30 secondes ;
   - le contexte chiffré (faits.md) ;
   - la méthode en 3 à 5 étapes, avec un exemple réel ;
   - l'erreur fréquente ;
   - ce qu'on ferait à la place du spectateur cette semaine ;
   - l'appel au rendez-vous.
3. **Tournage par lots** : 3 vidéos en une séance, le même jour. Le fondateur parle à partir d'un plan, pas d'un texte lu.
4. **Fiche YouTube** :
   - un titre qui reprend la question ;
   - une description de 150 à 300 mots avec les liens vers la page du site ;
   - des chapitres horodatés ;
   - des sous-titres relus ;
   - une miniature avec le visage.

## 1 bis. Le webinaire avec le client

Le client est la meilleure voix sur son métier. Chaque trimestre, on lui propose un webinaire de 30 à 45 minutes sur une question de sa cartographie.
- **Format** : l'animateur de l'agence pose les questions, le client et parfois l'un de ses clients répondent. L'enregistrement suit l'étape 2, puis le plan de déclinaison de l'étape 3.
- **Ce qu'on demande au client** : une date, une heure de préparation, la liste de ses invités. L'agence prépare tout le reste : l'invitation, la page d'inscription, le déroulé et la relance.
- **Mesure** : inscrits, présents, questions posées. Les questions vont dans la FAQ et dans la cartographie comme nouveaux prompts.

## 2. Après : la matière

```
python3 .claude/decupler-seo/scripts/matiere.py ajouter --youtube <url> --type video --sujet "<prompt principal>"
python3 .claude/decupler-seo/scripts/matiere.py ajouter --fichier transcription.txt --type webinaire --sujet "…"
```

La transcription brute reste dans `donnees/prive/matiere/`, hors dépôt. La fiche
anonymisée (`recherche/matiere/<id>.md`) liste les idées, les phrases fortes, les
exemples et les chiffres à vérifier.

## 3. Le plan de déclinaison (15 à 25 contenus)

| Contenu | Nombre | Règle |
|---|---|---|
| Section de guide ou page du site | 1 | La version de référence : intégration de la vidéo (VideoObject en @graph), transcription retravaillée en texte, FAQ |
| FAQ | 4 à 8 questions | Les questions posées pendant la séance ou dans les commentaires |
| Posts LinkedIn du fondateur | 4 à 6 | Un angle par post (une idée, un chiffre, une erreur, un exemple) ; voir `geo-linkedin` |
| Article LinkedIn long | 0 ou 1 | Angle propre, jamais la copie de la page (pas de canonique sur LinkedIn) |
| Newsletter | 1 | Écrite pour l'abonné, avec un lien vers la page |
| **Version web de la newsletter** | 1 | Une page du site par envoi, datée, avec un sommaire et des liens internes. Les newsletters hébergées ailleurs sont rarement lues par les IA, la page du site l'est |
| Formats courts (Shorts, Reels, extraits LinkedIn) | 4 à 6 | 30 à 60 s, une idée chacun, sous-titrés |
| Carrousel | 0 ou 1 | La méthode en étapes |
| Citation pour la presse ou un comparatif | 1 | Phrase courte, attribuable, qui peut entrer dans `hors_site.py` (accroche) |

Ordre de publication : la page du site d'abord, le jour même. Les autres canaux suivent sur 2 à 3 semaines, et chacun renvoie vers la page.

## 4. Mesure

- `matiere.py utilisee --id M0xx --page /slug/` à chaque contenu publié : on voit ce qui a servi.
- Au relevé IA suivant, on regarde si la vidéo ou la page apparaissent dans les pages lues (colonne `pages`).
- J+28 : `journal.py` sur la page du site.

## Interdits

- Aucune publication automatique sur LinkedIn ou YouTube : brouillons seulement, un humain publie.
- Pas de transcription brute publiée telle quelle : on la retravaille en texte lisible.
- Aucun propos de client, de prospect ou d'appel commercial sans anonymisation et accord.
