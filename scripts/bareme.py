#!/usr/bin/env python3
"""La porte du barème : une page neuve passe, ou ne passe pas, avec ses corrections et ses questions.

    python3 bareme.py passer <fichier> "<mot-clé>" --challenger bat [--rendu page.html] [--url URL]
        [--marque NOM] [--question "…?"] [--question-bloquante "…?"] [--lot AAAA-MM-JJ]
        [--html donnees/tableau-de-bord.html] [--projet-id ID] [--json]
    python3 bareme.py etat [--page <fichier ou URL>] [--json]

Pourquoi un script : l'agent `seo-relecteur-bareme` juge, mais les cinq contrôles et la
règle des deux tours ne doivent pas dépendre de sa bonne volonté. Dans l'ordre :

1. `controle_contenu.py --strict` : aucune erreur ni aucun avertissement ;
2. `humanisation.py` : score sous le seuil (`relecture.humanisation_max`, 25) ;
3. `scores_page.py` : SEO au seuil (`relecture.seuil_seo`, 85), les cinq autres notes au seuil
   (`relecture.seuil_notes`, 80), sur le HTML rendu ;
4. verdict de l'agent `seo-challenger-serp` : « bat » le top 5 (égalité ou en dessous : non) ;
5. chaque chiffre de la page se trouve dans `memoire/faits.md` (sinon : retirer, ou question au
   propriétaire pour le confirmer avec sa source).

Décision : `passe` (code 0) ; `ne passe pas` (code 1, le rédacteur corrige et relance) ;
`en attente` (code 2 : tout passe, mais une question bloquante attend le propriétaire) ;
`ne part pas` (code 3 : second tour encore en échec, la page remonte à l'humain avec ses
corrections dans `rapports/a-valider.md`). Le nombre de tours se lit dans `journal/bareme.csv` :
`relecture.bareme_tours_max` (2) au plus.

Les questions au propriétaire (fait manquant, accord pour nommer un client, capture, chiffre à
confirmer) sont fermées (réponse oui ou non) et vont au lot de la page de suivi : avec `--html`,
le script les y ajoute lui-même (`pilotage.py ajouter --type decision --statut proposee
--qui <pilotage.proprietaire> --lot <date>`) ; sans, il imprime les commandes. Une question non
bloquante n'arrête pas la page : elle part en brouillon avec la question dans son action.

Bibliothèque standard uniquement (scores_page.py, lui, demande beautifulsoup4).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html as html_lib
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
from _projet import lire_valeur, racine_projet  # noqa: E402

COLONNES = ["date", "page", "tour", "decision", "echecs", "corrections", "questions"]
CODES = {"passe": 0, "ne passe pas": 1, "en attente": 2, "ne part pas": 3}
VERDICTS_CHALLENGER = ("bat", "egalite", "dessous")

# Un nombre : milliers séparés par une espace (insécable ou fine), décimale à la virgule ou au point.
NOMBRE = re.compile(r"(?<![\w/.,:-])(\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d{1,3}(?:,\d{3})+(?![,.]?\d)|\d+)(?:[,.](\d+))?(?![\w/:-])")
UNITES = re.compile(
    r"^\s?(?:%|€|\$|k€|m€|euros?|dollars?|usd|sar|riyals?|dt|dinars?|fois|x\b|jours?|semaines?|mois|ans?\b|années?|"
    r"heures?|h\b|minutes?|min\b|clients?|patients?|avis|pages?|leads?|demandes?|visites?|visiteurs?|clics?|"
    r"impressions?|citations?|requêtes?|mots-clés?|positions?|places?|entreprises?|sociétés?|chirurgiens?|"
    r"cliniques?|élèves?|étudiants?|points?|millions?|milliards?|k\b|m\b)", re.I)
ANNEE = re.compile(r"^(19|20)\d{2}$")
QUESTION_OUVERTE = re.compile(r"^\s*(que|quel|quelle|quels|quelles|comment|pourquoi|combien|où|qui|quand)\b", re.I)


# ─── Réglages et chiffres (testés) ────────────────────────────────

def reglage(cle: str, defaut: int) -> int:
    try:
        return int(float(lire_valeur(f"relecture.{cle}", str(defaut)) or defaut))
    except ValueError:
        return defaut


def reglages() -> dict:
    return {"seuil_seo": reglage("seuil_seo", 85), "seuil_notes": reglage("seuil_notes", 80),
            "humanisation_max": reglage("humanisation_max", 25), "tours_max": reglage("bareme_tours_max", 2),
            "proprietaire": lire_valeur("pilotage.proprietaire").strip() or "propriétaire",
            "projet_id": lire_valeur("pilotage.projet_id").strip()}


def texte_visible(fichier: Path) -> str:
    """Le texte qu'un lecteur voit (et les chaînes d'un contenu JSON), sans adresses ni balises."""
    brut = fichier.read_text(encoding="utf-8", errors="replace")
    if fichier.suffix == ".json":
        chaines: list[str] = []

        def parcourir(x):
            if isinstance(x, str):
                if not re.match(r"^(https?:|/|#|\d{4}-\d{2}-\d{2})", x.strip()):
                    chaines.append(x)
            elif isinstance(x, dict):
                for v in x.values():
                    parcourir(v)
            elif isinstance(x, list):
                for v in x:
                    parcourir(v)
        try:
            parcourir(json.loads(brut))
        except json.JSONDecodeError:
            return brut
        brut = "\n".join(chaines)
    if fichier.suffix in (".html", ".htm") or "<p" in brut:
        brut = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", brut)
        brut = re.sub(r"(?s)<[^>]+>", " ", brut)
        brut = html_lib.unescape(brut)
    return re.sub(r"https?://\S+|\]\([^)]*\)", " ", brut)


def normaliser(entier: str, decimale: str | None) -> str:
    n = re.sub(r"[ \u00a0\u202f,]", "", entier).lstrip("0") or "0"
    return f"{n}.{decimale.rstrip('0')}" if decimale and decimale.rstrip("0") else n


def chiffres_du_texte(texte: str) -> list[tuple[str, str]]:
    """Les chiffres qui affirment un fait : un nombre suivi d'une unité, ou tout nombre de 10 et plus
    qui n'est pas une année. Les petits nombres sans unité (3 étapes, H2 n° 2) ne sont pas des faits."""
    vus, sortie = set(), []
    for m in NOMBRE.finditer(texte):
        entier, dec = m.group(1), m.group(2)
        valeur = normaliser(entier, dec)
        suite = texte[m.end():m.end() + 14]
        unite = UNITES.match(suite)
        avec_unite = bool(unite)
        try:
            grand = float(valeur) >= 10
        except ValueError:
            grand = False
        if not avec_unite and (not grand or ANNEE.match(valeur)):
            continue
        brut = (m.group(0) + (unite.group(0) if unite else "")).strip()
        if valeur not in vus:
            vus.add(valeur)
            sortie.append((brut, valeur))
    return sortie


def nombres_des_faits(texte: str) -> set[str]:
    return {normaliser(m.group(1), m.group(2)) for m in NOMBRE.finditer(texte)}


def chiffres_absents(texte_page: str, texte_faits: str) -> list[str]:
    connus = nombres_des_faits(texte_faits)
    return [brut for brut, valeur in chiffres_du_texte(texte_page) if valeur not in connus]


def question_fermee(q: str) -> str:
    """Une question au propriétaire se répond par oui ou non : on refuse « Quel… ? », « Combien… ? »."""
    q = q.strip()
    if QUESTION_OUVERTE.match(q):
        raise SystemExit(f"✗ question ouverte : « {q} ». Reformulez-la pour qu'elle se réponde par oui ou non "
                         "(ex. « Confirmez-vous 40 clients, source : CRM au 01/12 ? »).")
    return q if q.endswith("?") else q + " ?"


def decider(echecs: list[str], bloquantes: list[str], tour: int, tours_max: int) -> str:
    if echecs:
        return "ne part pas" if tour >= tours_max else "ne passe pas"
    return "en attente" if bloquantes else "passe"


# ─── Journal des tours ────────────────────────────────────────────

def chemin_journal() -> Path:
    return racine_projet() / "journal" / "bareme.csv"


def lire_journal() -> list[dict]:
    f = chemin_journal()
    if not f.is_file():
        return []
    with f.open(encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def cle_page(page: str) -> str:
    return page.strip().rstrip("/").lower()


def tour_suivant(lignes: list[dict], page: str) -> int:
    """1 + les échecs consécutifs de la page depuis sa dernière sortie (passe, en attente, ne part pas)."""
    n = 0
    for l in reversed([l for l in lignes if cle_page(l.get("page", "")) == cle_page(page)]):
        if l.get("decision") != "ne passe pas":
            break
        n += 1
    return n + 1


def inscrire(ligne: dict) -> None:
    f = chemin_journal()
    neuf = not f.is_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=COLONNES)
        if neuf:
            w.writeheader()
        w.writerow(ligne)


# ─── Les cinq contrôles ───────────────────────────────────────────

def lancer(script: str, *args: str) -> tuple[int, dict]:
    try:
        r = subprocess.run([sys.executable, str(ICI / script), *args], capture_output=True, text=True, timeout=300)
    except Exception as exc:  # un script qui ne tourne pas est un échec, jamais un succès
        return 99, {"erreur": str(exc)[:200]}
    try:
        return r.returncode, json.JSONDecoder().raw_decode(r.stdout.strip())[0]
    except (ValueError, IndexError):
        return r.returncode, {"erreur": (r.stderr or r.stdout).strip()[-300:]}


def controler(fichier: Path, rendu: Path | None, motcle: str, url: str, marque: str, challenger: str,
              faits: Path, r: dict) -> tuple[list[dict], list[str]]:
    """Les cinq étapes, dans l'ordre. Renvoie le détail et les chiffres absents de faits.md."""
    etapes = []
    code, c = lancer("controle_contenu.py", str(fichier), "--strict", "--json")
    pb = (c.get("erreurs") or []) + (c.get("avertissements") or [])
    etapes.append({"etape": "controle_contenu --strict", "ok": code == 0 and not c.get("erreur"),
                   "mesure": f"{len(c.get('erreurs') or [])} erreur(s), {len(c.get('avertissements') or [])} avertissement(s)",
                   "corrections": [str(x) for x in pb][:8] or ([c["erreur"]] if c.get("erreur") else [])})

    code, h = lancer("humanisation.py", str(fichier), "--json")
    score = h.get("score")
    ok = isinstance(score, (int, float)) and score <= r["humanisation_max"]
    etapes.append({"etape": "humanisation", "ok": ok,
                   "mesure": f"score {score} (seuil {r['humanisation_max']}, visée 10)",
                   "corrections": [] if ok else [f"passe d'humanisation (seo-humanisation) : score {score} > "
                                                 f"{r['humanisation_max']} ; reprendre d'abord les signaux les plus forts"]})

    if rendu is None:
        etapes.append({"etape": "scores_page", "ok": False, "mesure": "HTML rendu absent",
                       "corrections": ["fournir le HTML rendu de la page (--rendu) : les 6 notes se mesurent sur la page vue"]})
    else:
        args = [str(rendu), motcle, "--seuil", str(r["seuil_notes"]), "--seuil-seo", str(r["seuil_seo"])]
        args += (["--url", url] if url else []) + (["--marque", marque] if marque else []) + ["--json"]
        code, s = lancer("scores_page.py", *args)
        notes = {k: v for k, v in s.items() if isinstance(v, dict) and "note" in v}
        sous = [k for k, v in notes.items() if v["note"] < v["seuil"]]
        etapes.append({"etape": "scores_page", "ok": bool(notes) and not sous,
                       "mesure": ", ".join(f"{k} {v['note']}/{v['seuil']}" for k, v in notes.items()) or s.get("erreur", "?"),
                       "corrections": [f"{k} {notes[k]['note']} < {notes[k]['seuil']} : " + "; ".join(notes[k]["a_reprendre"][:3])
                                       for k in sorted(sous, key=lambda k: notes[k]["note"])]
                       or ([] if notes else ["scores_page.py n'a rien rendu : " + str(s.get("erreur", ""))])})

    ok = challenger == "bat"
    etapes.append({"etape": "challenger SERP", "ok": ok, "mesure": challenger or "absent",
                   "corrections": [] if ok else
                   ["lancer l'agent seo-challenger-serp et passer son verdict (--challenger)" if not challenger else
                    f"verdict « {challenger} » : appliquer les 3 manques du challenger (sections, données sourcées, format) "
                    "jusqu'à battre la meilleure page du top 5 sur 5 axes, avec 3 éléments d'information gain"]})

    texte_faits = faits.read_text(encoding="utf-8") if faits.is_file() else ""
    absents = chiffres_absents(texte_visible(fichier), texte_faits)
    etapes.append({"etape": "chiffres dans faits.md", "ok": not absents,
                   "mesure": f"{len(absents)} chiffre(s) absent(s) de {faits.name}" if texte_faits else f"{faits} introuvable",
                   "corrections": [f"« {x} » absent de faits.md : le retirer, ou l'ajouter à faits.md avec sa source et sa "
                                   "date si elle existe (sinon question au propriétaire)" for x in absents[:10]]})
    return etapes, absents


# ─── Questions au lot ─────────────────────────────────────────────

def commandes_questions(questions: list[tuple[str, bool]], page: str, r: dict, lot: str, html: str,
                        projet_id: str) -> list[list[str]]:
    cmds = []
    for q, bloquante in questions:
        pourquoi = (f"{page} : la page attend cette réponse pour partir" if bloquante
                    else f"{page} : brouillon prêt, la réponse s'intègre à la relecture")
        c = ["python3", str(ICI / "pilotage.py"), "ajouter", "--html", html or "donnees/tableau-de-bord.html",
             "--projet-id", projet_id or "<pilotage.projet_id>", "--titre", f"Question : {q}", "--type", "decision",
             "--statut", "proposee", "--qui", r["proprietaire"], "--page", page, "--pourquoi", pourquoi]
        if lot:
            c += ["--lot", lot]
        cmds.append(c)
    return cmds


def remonter(page: str, corrections: list[str]) -> None:
    f = racine_projet() / "rapports" / "a-valider.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    entete = "" if f.is_file() else "# À valider\n\n"
    with f.open("a", encoding="utf-8") as h:
        h.write(entete + f"- {dt.date.today().isoformat()} · **{page}** ne part pas (porte du barème, 2e tour) : "
                + " | ".join(corrections[:6]) + "\n")


# ─── Commandes ────────────────────────────────────────────────────

def cmd_passer(a) -> int:
    r = reglages()
    fichier = Path(a.fichier)
    if not fichier.is_file():
        raise SystemExit(f"✗ introuvable : {fichier}")
    rendu = Path(a.rendu) if a.rendu else (fichier if fichier.suffix in (".html", ".htm") else None)
    challenger = (a.challenger or "").strip().lower().replace("é", "e")
    if challenger and challenger not in VERDICTS_CHALLENGER:
        raise SystemExit(f"✗ --challenger : attendu {', '.join(VERDICTS_CHALLENGER)}")
    page = a.url or str(fichier)
    faits = Path(a.faits) if a.faits else racine_projet() / "memoire" / "faits.md"
    etapes, absents = controler(fichier, rendu, a.motcle, a.url or "", a.marque or "", challenger, faits, r)
    echecs = [e["etape"] for e in etapes if not e["ok"]]
    corrections = [c for e in etapes for c in e["corrections"]]

    questions = [(question_fermee(q), False) for q in a.question or []]
    questions += [(question_fermee(q), True) for q in a.question_bloquante or []]
    questions += [(question_fermee(f"Le chiffre « {x} » de la page est-il exact, avec une source datée à consigner "
                                  "dans faits.md (oui : je l'ajoute ; non : il sort de la page)"), False)
                  for x in absents[:5]]
    bloquantes = [q for q, b in questions if b]

    lignes = lire_journal()
    tour = tour_suivant(lignes, page)
    decision = decider(echecs, bloquantes, tour, r["tours_max"])
    inscrire({"date": dt.date.today().isoformat(), "page": page, "tour": tour, "decision": decision,
              "echecs": " | ".join(echecs), "corrections": " | ".join(corrections)[:2000],
              "questions": " | ".join(q for q, _ in questions)[:1000]})
    if decision == "ne part pas":
        remonter(page, corrections)

    cmds = commandes_questions(questions, page, r, a.lot or "", a.html or "", a.projet_id or r["projet_id"])
    ajoutees = 0
    if a.html and cmds:
        for c in cmds:
            if subprocess.run([sys.executable, *c[1:]], capture_output=True, text=True).returncode == 0:
                ajoutees += 1

    if a.json:
        print(json.dumps({"page": page, "tour": tour, "tours_max": r["tours_max"], "decision": decision,
                          "etapes": etapes, "corrections": corrections,
                          "questions": [{"question": q, "bloquante": b} for q, b in questions],
                          "questions_ajoutees_au_lot": ajoutees,
                          "commandes_questions": [shlex.join(c) for c in cmds] if not a.html else []},
                         ensure_ascii=False, indent=1))
    else:
        print(f"  Porte du barème · {page} · tour {tour}/{r['tours_max']}")
        for e in etapes:
            print(f"  {'✓' if e['ok'] else '✗'} {e['etape']:<26} {e['mesure']}")
            for c in e["corrections"]:
                print(f"       · {c}")
        libelle = {"passe": "PASSE : la page part en brouillon au lot.",
                   "ne passe pas": "NE PASSE PAS : le rédacteur applique les corrections, puis bareme.py passer (tour suivant).",
                   "en attente": "EN ATTENTE : tout passe, la page attend la réponse du propriétaire à la question bloquante.",
                   "ne part pas": "NE PART PAS : second tour en échec, la page remonte à l'humain (rapports/a-valider.md)."}
        print("\n  " + libelle[decision])
        if questions:
            print(f"\n  Questions au propriétaire ({r['proprietaire']}) :")
            for q, b in questions:
                print(f"    - {'[bloquante] ' if b else ''}{q}")
            if a.html:
                print(f"  {ajoutees}/{len(cmds)} ajoutée(s) au lot de la page de suivi.")
            else:
                print("  Pour les mettre au lot :")
                for c in cmds:
                    print("    " + shlex.join(c))
    return CODES[decision]


def cmd_etat(a) -> int:
    lignes = lire_journal()
    if a.page:
        lignes = [l for l in lignes if cle_page(l.get("page", "")) == cle_page(a.page)]
    dernieres: dict[str, dict] = {}
    for l in lignes:
        dernieres[cle_page(l["page"])] = l
    if a.json:
        print(json.dumps(list(dernieres.values()), ensure_ascii=False, indent=1))
        return 0
    if not dernieres:
        print("  Aucune page passée à la porte du barème.")
    for l in dernieres.values():
        print(f"  {l['date']} · {l['page']} · tour {l['tour']} · {l['decision']}" + (f" · {l['echecs']}" if l["echecs"] else ""))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Porte du barème : passe ou ne passe pas, corrections et questions")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("passer", help="les cinq contrôles d'une page, la décision et les questions")
    p.add_argument("fichier", help="la page relue : .html, .md ou contenu .json")
    p.add_argument("motcle")
    p.add_argument("--rendu", help="HTML rendu de la page, si le fichier n'est pas déjà du HTML")
    p.add_argument("--url")
    p.add_argument("--marque", default="")
    p.add_argument("--challenger", help="verdict de seo-challenger-serp : bat, egalite, dessous")
    p.add_argument("--faits", help="défaut : memoire/faits.md")
    p.add_argument("--question", action="append", help="question fermée au propriétaire, la page part sans la réponse")
    p.add_argument("--question-bloquante", action="append", help="question fermée sans laquelle la page ne part pas")
    p.add_argument("--lot", help="AAAA-MM-JJ : lot de la page de suivi où ranger les questions")
    p.add_argument("--html", help="page de suivi (donnees/tableau-de-bord.html) : les questions y sont ajoutées")
    p.add_argument("--projet-id", help="défaut : pilotage.projet_id")
    p.add_argument("--json", action="store_true")
    p.set_defaults(f=cmd_passer)
    p = sub.add_parser("etat", help="dernière décision par page")
    p.add_argument("--page")
    p.add_argument("--json", action="store_true")
    p.set_defaults(f=cmd_etat)
    a = ap.parse_args()
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
