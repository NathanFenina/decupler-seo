#!/usr/bin/env python3
"""Journal des modifications SEO et mesure de leur effet à J+28.

    python3 journal.py ajouter --url https://exemple.com/page --type title \\
        --avant "Ancien titre" --apres "Nouveau titre" --requete "mot clé" \\
        --clics 41 --impressions 3200 --position 11.4 --ctr 1.3
    python3 journal.py echeances
    python3 journal.py mesurer --id 7 --clics 96 --impressions 3350 --position 7.2 --ctr 2.9 --temoin 4
    python3 journal.py a-annuler
    python3 journal.py bilan [--ecrire]
    python3 journal.py en-mesure --url https://exemple.com/page   # 1 si la page est en mesure

Mesurer avant de conclure : tant qu'une page a une modification non mesurée de
moins de 28 jours, aucune conclusion ne se tire sur elle et rien d'autre n'y touche
(`en-mesure` le dit, code retour 1). Le bilan transforme les types qui marchent ou
nuisent (au moins 3 mesures jugeables) en règles rattachées au skill concerné :
bloc automatique de `memoire/apprentissages.md`, et section « Règles apprises » du
skill projet indiqué par `apprentissage.skill_projet` dans la config.

Avec --auto, les chiffres viennent directement de Search Console (gsc.py) :
    python3 journal.py ajouter --url … --type title --avant … --apres … --auto
    python3 journal.py mesurer-tout --auto      # toutes les échéances, témoin compris

Toute modification publiée par le dispositif passe par ici AVANT d'être
considérée comme faite. Sans situation de départ enregistrée, on ne saura
jamais si elle a aidé ou nui — et une publication automatique qu'on ne peut
ni évaluer ni annuler n'est pas défendable.

Les chiffres (clics, impressions, position, CTR) sont ceux de Search Console
sur les 28 jours précédant la modification, puis sur les 28 jours précédant
la mesure. Mêmes durées de part et d'autre, sinon la comparaison est fausse.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _projet import charger_env, lire_valeur, racine_projet  # noqa: E402

COLONNES = [
    "id", "date", "url", "requete", "type", "niveau", "avant", "apres",
    "clics_avant", "impressions_avant", "position_avant", "ctr_avant",
    "date_mesure", "clics_apres", "impressions_apres", "position_apres", "ctr_apres",
    "variation_temoin_pct", "verdict", "note",
]
TYPES = ["title", "meta", "faq", "schema", "maillage", "contenu", "reecriture-section", "page-neuve", "technique", "conversion"]
NIVEAUX = {"title": "automatique", "meta": "automatique", "faq": "automatique",
           "schema": "automatique", "maillage": "automatique", "technique": "automatique",
           "contenu": "validation", "reecriture-section": "validation", "page-neuve": "validation",
           "conversion": "validation"}

# Le skill de méthode qui décide de chaque type de modification : c'est lui qui doit
# lire la règle tirée des mesures avant de reproposer ce type sur le site.
SKILL_PAR_TYPE = {"title": "seo-meta-serp", "meta": "seo-meta-serp", "faq": "seo-faq-paa",
                  "schema": "seo-schema-jsonld", "maillage": "seo-maillage-interne",
                  "contenu": "seo-optimisation-onpage", "reecriture-section": "seo-optimisation-onpage",
                  "page-neuve": "seo-redaction", "technique": "seo-technique-autofix",
                  "conversion": "seo-copywriting"}

# En dessous de ce volume de clics, une variation en pourcentage ne veut rien
# dire (passer de 2 à 4 clics fait +100 %) : on juge alors sur la position.
CLICS_MIN_POUR_JUGER_EN_CLICS = 20

# En dessous, la variation du groupe témoin est trop bruitée pour corriger
# quoi que ce soit (constaté sur un site réel : 20 → 50 clics, soit +150 %).
TEMOIN_CLICS_MIN = 200


def reglages() -> dict:
    defauts = {"delai_jours": 28, "impressions_min_pour_juger": 100,
               "seuil_gain_pct": 10.0, "seuil_perte_pct": -15.0}
    for cle in defauts:
        valeur = lire_valeur(f"mesure.{cle}")
        if valeur:
            try:
                defauts[cle] = float(valeur)
            except ValueError:
                pass
    return defauts


def chemin_journal() -> Path:
    return racine_projet() / "journal" / "modifications.csv"


def lire() -> list[dict]:
    chemin = chemin_journal()
    if not chemin.is_file():
        return []
    with open(chemin, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ecrire(lignes: list[dict]) -> None:
    chemin = chemin_journal()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES)
        w.writeheader()
        for l in lignes:
            w.writerow({c: l.get(c, "") for c in COLONNES})


def nombre(v) -> float | None:
    try:
        return float(str(v).replace(",", ".").replace("%", "").strip())
    except (TypeError, ValueError):
        return None


def juger(l: dict, r: dict) -> tuple[str, str]:
    """Renvoie (verdict, explication). Verdicts : gain, neutre, perte, insuffisant."""
    c0, c1 = nombre(l["clics_avant"]), nombre(l["clics_apres"])
    i0 = nombre(l["impressions_avant"])
    p0, p1 = nombre(l["position_avant"]), nombre(l["position_apres"])
    temoin = nombre(l.get("variation_temoin_pct")) or 0.0

    if i0 is None or c0 is None or c1 is None:
        return "insuffisant", "situation de départ ou d'arrivée manquante"
    if i0 < r["impressions_min_pour_juger"]:
        return "insuffisant", f"{int(i0)} impressions au départ, sous le seuil de {int(r['impressions_min_pour_juger'])}"

    if c0 >= CLICS_MIN_POUR_JUGER_EN_CLICS:
        brut = (c1 - c0) / c0 * 100
        net = brut - temoin
        detail = f"clics {int(c0)} → {int(c1)} ({brut:+.0f} %, témoin {temoin:+.0f} %, net {net:+.0f} %)"
        if net >= r["seuil_gain_pct"] and c1 - c0 >= 3:
            return "gain", detail
        if net <= r["seuil_perte_pct"] and c0 - c1 >= 3:
            return "perte", detail
        return "neutre", detail

    # Peu de clics : la position est le seul signal exploitable.
    if p0 is None or p1 is None:
        return "insuffisant", f"seulement {int(c0)} clics au départ et position absente"
    ecart = p0 - p1  # positif = la page est montée
    detail = f"position {p0:.1f} → {p1:.1f} ({ecart:+.1f}), {int(c0)} → {int(c1)} clics"
    if ecart >= 2:
        return "gain", detail
    if ecart <= -3:
        return "perte", detail
    return "neutre", detail


def cmd_ajouter(a) -> int:
    lignes = lire()
    r = reglages()
    prochain = max((int(l["id"]) for l in lignes if l["id"].isdigit()), default=0) + 1
    aujourd_hui = dt.date.today()
    if a.auto:
        m = releve(a.url)
        if m is None:
            return 2
        a.clics, a.impressions, a.position, a.ctr = m["clics"], m["impressions"], m["position"], m["ctr"]
        print(f"  Search Console {m['debut']} → {m['fin']} : {m['clics']} clics, "
              f"{m['impressions']} impressions, position {m['position']}")
    ligne = {
        "id": str(prochain), "date": aujourd_hui.isoformat(), "url": a.url,
        "requete": a.requete or "", "type": a.type, "niveau": NIVEAUX.get(a.type, ""),
        "avant": a.avant or "", "apres": a.apres or "",
        "clics_avant": a.clics if a.clics is not None else "",
        "impressions_avant": a.impressions if a.impressions is not None else "",
        "position_avant": a.position if a.position is not None else "",
        "ctr_avant": a.ctr if a.ctr is not None else "",
        "date_mesure": (aujourd_hui + dt.timedelta(days=int(r["delai_jours"]))).isoformat(),
        "note": a.note or "",
    }
    lignes.append(ligne)
    ecrire(lignes)
    print(f"  ✓ Modification #{prochain} journalisée ({a.type} sur {a.url}), mesure le {ligne['date_mesure']}")
    if a.clics is None or a.impressions is None:
        print("  ! Situation de départ incomplète : cette modification ne pourra pas être jugée.")
        print("    Relevez clics et impressions des 28 derniers jours dans Search Console.")
    return 0


def cmd_echeances(a) -> int:
    aujourd_hui = dt.date.today().isoformat()
    dues = [l for l in lire() if not l["verdict"] and l["date_mesure"] and l["date_mesure"] <= aujourd_hui]
    if a.json:
        print(json.dumps(dues, ensure_ascii=False, indent=1))
        return 0
    if not dues:
        print("  Aucune modification à mesurer aujourd'hui.")
        return 0
    print(f"  {len(dues)} modification(s) à mesurer :\n")
    for l in dues:
        print(f"  #{l['id']:<4} {l['type']:<18} {l['url']}")
        print(f"        requête : {l['requete'] or '—'} · départ : {l['clics_avant'] or '?'} clics, "
              f"position {l['position_avant'] or '?'} · journalisée le {l['date']}")
    print("\n  Relevez les 28 derniers jours dans Search Console pour chaque URL, puis :")
    print("  journal.py mesurer --id N --clics … --impressions … --position … --ctr … --temoin …")
    print("  --temoin = variation des clics (en %) des pages NON modifiées du site sur la même")
    print("  période. Elle neutralise la saisonnalité et les mises à jour Google.")
    return 0


def releve(url: str, fin: dt.date | None = None) -> dict | None:
    """Chiffres Search Console d'une URL sur 28 jours, ou None avec un message clair."""
    import gsc
    try:
        return gsc.mesures_page(url, fin)
    except gsc.ErreurGSC as exc:
        print(f"  ✗ Search Console : {exc}")
        return None


def temoin_pour(ligne: dict, lignes: list[dict]) -> float | None:
    """Variation des pages non modifiées entre la fenêtre de départ et aujourd'hui.

    On exclut toute URL modifiée depuis le début de la fenêtre de départ :
    une page elle-même en cours de modification ne peut pas servir de référence.
    """
    import gsc
    debut_modif = dt.date.fromisoformat(ligne["date"])
    avant_fin = debut_modif - dt.timedelta(days=gsc.LATENCE_JOURS)
    borne = avant_fin - dt.timedelta(days=28)
    exclure = {l["url"] for l in lignes if l["date"] and dt.date.fromisoformat(l["date"]) >= borne}
    try:
        t = gsc.variation_temoin(avant_fin, dt.date.today(), exclure)
    except gsc.ErreurGSC as exc:
        print(f"  ! Témoin indisponible ({exc}) — mesure sans correction de saisonnalité.")
        return None
    # Sur un petit site, les pages non modifiées peuvent ne peser que quelques
    # dizaines de clics : passer de 20 à 50 donne +150 %, ce qui ferait passer
    # toute modification pour une perte. Un témoin aussi mince est du bruit.
    if t["clics_avant"] < TEMOIN_CLICS_MIN:
        print(f"  ! Témoin écarté : {t['clics_avant']} clics sur les pages non modifiées, sous le "
              f"seuil de {TEMOIN_CLICS_MIN}. Mesure sans correction de saisonnalité.")
        return None
    return t["variation_pct"]


def cmd_mesurer_tout(a) -> int:
    """Mesure toutes les échéances d'un coup. C'est ce qu'appelle la routine mensuelle."""
    lignes = lire()
    aujourd_hui = dt.date.today().isoformat()
    dues = [l for l in lignes if not l["verdict"] and l["date_mesure"] and l["date_mesure"] <= aujourd_hui]
    if not dues:
        print("  Aucune modification à mesurer aujourd'hui.")
        return 0
    if not a.auto:
        print(f"  {len(dues)} échéance(s). Sans --auto, mesurez-les une à une avec `mesurer`.")
        return 1
    # Un seul calcul de témoin par date de modification : c'est la requête la plus lourde.
    temoins: dict[str, float | None] = {}
    for l in dues:
        m = releve(l["url"])
        if m is None:
            return 2
        if l["date"] not in temoins:
            temoins[l["date"]] = temoin_pour(l, lignes)
        l.update({"clics_apres": m["clics"], "impressions_apres": m["impressions"],
                  "position_apres": m["position"] if m["position"] is not None else "",
                  "ctr_apres": m["ctr"],
                  "variation_temoin_pct": temoins[l["date"]] if temoins[l["date"]] is not None else ""})
        verdict, detail = juger(l, reglages())
        l["verdict"] = verdict
        l["note"] = (l.get("note", "") + f" | mesuré le {dt.date.today()} : {detail}").strip(" |")
        icone = {"gain": "🟢", "neutre": "⚪", "perte": "🔴", "insuffisant": "·"}[verdict]
        print(f"  {icone} #{l['id']} {l['type']:<18} {verdict:<11} {detail}")
    ecrire(lignes)
    print(f"\n  {len(dues)} mesure(s) enregistrée(s) dans {chemin_journal()}")
    return 0


def cmd_mesurer(a) -> int:
    lignes = lire()
    cible = next((l for l in lignes if l["id"] == str(a.id)), None)
    if not cible:
        print(f"  ✗ Modification #{a.id} introuvable.")
        return 1
    if a.auto:
        m = releve(cible["url"])
        if m is None:
            return 2
        a.clics, a.impressions, a.position, a.ctr = m["clics"], m["impressions"], m["position"], m["ctr"]
        if a.temoin is None:
            a.temoin = temoin_pour(cible, lignes)
    elif a.clics is None or a.impressions is None:
        print("  ✗ Donnez --clics et --impressions, ou --auto pour les relever dans Search Console.")
        return 1
    cible.update({
        "clics_apres": a.clics, "impressions_apres": a.impressions,
        "position_apres": a.position if a.position is not None else "",
        "ctr_apres": a.ctr if a.ctr is not None else "",
        "variation_temoin_pct": a.temoin if a.temoin is not None else "",
    })
    verdict, detail = juger(cible, reglages())
    cible["verdict"] = verdict
    cible["note"] = (cible.get("note", "") + f" | mesuré le {dt.date.today()} : {detail}").strip(" |")
    ecrire(lignes)
    icone = {"gain": "🟢", "neutre": "⚪", "perte": "🔴", "insuffisant": "·"}[verdict]
    print(f"  {icone} #{a.id} {cible['type']} — {verdict} : {detail}")
    if verdict == "perte":
        print(f"     Retour arrière proposé : remettre « {cible['avant'][:80]} »")
    return 0


def cmd_a_annuler(a) -> int:
    pertes = [l for l in lire() if l["verdict"] == "perte"]
    if not pertes:
        print("  Aucune modification à annuler.")
        return 0
    print(f"  {len(pertes)} modification(s) ont fait baisser leur page :\n")
    for l in pertes:
        print(f"  #{l['id']} {l['type']} — {l['url']}")
        print(f"     remettre : {l['avant'][:100]}")
        print(f"     mesure   : {l['note'].split('|')[-1].strip()}\n")
    print("  Un retour arrière est lui-même une modification : journalisez-le.")
    return 0


DEBUT_AUTO = "<!-- journal.py bilan : début (bloc réécrit à chaque bilan, ne pas éditer) -->"
FIN_AUTO = "<!-- journal.py bilan : fin -->"


def regle_de(sens: str, type_: str, c: Counter, j: int) -> str:
    skill = SKILL_PAR_TYPE.get(type_, "seo-cycle")
    if sens == "marche":
        action = "à proposer en priorité sur ce site"
    else:
        action = ("ne plus le proposer par défaut sur ce site ; une exception se justifie dans "
                  "memoire/decisions.md, et on préfère ajouter (section, FAQ, lien) que réécrire")
    return f"- `{skill}` · « {type_} » : {action} ({c['gain']} gains, {c['perte']} pertes sur {j} mesures)"


def ecrire_apprentissages(chemin: Path, apprentissages: list, nb_mesurees: int) -> None:
    """Écrit les apprentissages du bilan dans memoire/apprentissages.md.

    Sans cette étape, le bilan affichait « À reporter dans
    memoire/apprentissages.md » et personne ne le reportait : le fichier
    restait vide alors que des centaines de mesures existaient. Le bloc
    automatique est encadré de marqueurs et réécrit à chaque bilan ; tout ce
    qui est écrit à la main hors du bloc est conservé.
    """
    aujourd_hui = dt.date.today().isoformat()
    marche = [x for x in apprentissages if x[0] == "marche"]
    echoue = [x for x in apprentissages if x[0] == "echoue"]

    def ligne(sens, type_, c, j):
        libelle = "fonctionne" if sens == "marche" else "nuit souvent"
        return (f"- « {type_} » {libelle} sur ce site : {c['gain']} gains, {c['neutre']} neutres, "
                f"{c['perte']} pertes sur {j} mesures jugeables (bilan du {aujourd_hui})")

    bloc = [DEBUT_AUTO, "",
            f"Bilan du {aujourd_hui} : {nb_mesurees} modification(s) mesurée(s) à J+28. "
            "Règle : au moins 3 mesures jugeables du même type ; « fonctionne » à 60 % de gains, "
            "« nuit souvent » à 40 % de pertes.", "",
            "## Ce qui marche ici", ""]
    bloc += [ligne(*x) for x in marche] or ["_(aucun type de modification ne passe le seuil pour l'instant)_"]
    bloc += ["", "## Ce qui ne marche pas ici", ""]
    bloc += [ligne(*x) for x in echoue] or ["_(aucun type de modification ne passe le seuil pour l'instant)_"]
    bloc += ["", "## Règles par skill", "",
             "Lues par le skill concerné avant de proposer ce type de modification sur ce site.", ""]
    bloc += [regle_de(*x) for x in apprentissages] or ["_(aucune règle tirée des mesures pour l'instant)_"]
    bloc += ["", FIN_AUTO]
    texte_bloc = "\n".join(bloc)

    entete = ("# Apprentissages\n\nCe qui a été mesuré sur **ce** site, à J+28, par `seo-journal-mesure`.\n"
              "Un apprentissage n'entre ici que s'il repose sur au moins trois\n"
              "modifications du même type : un cas isolé est du bruit.\n")
    if chemin.is_file():
        actuel = chemin.read_text(encoding="utf-8")
    else:
        actuel = entete
    if DEBUT_AUTO in actuel and FIN_AUTO in actuel:
        avant, _, reste = actuel.partition(DEBUT_AUTO)
        _, _, apres = reste.partition(FIN_AUTO)
        nouveau = avant + texte_bloc + apres
    else:
        # Première écriture : on retire les sections vides du gabarit, on garde le reste.
        garde = actuel.replace("## Ce qui marche ici\n\n_(aucun apprentissage mesuré pour l'instant)_\n", "")
        garde = garde.replace("## Ce qui ne marche pas ici\n\n_(aucun apprentissage mesuré pour l'instant)_\n", "")
        nouveau = garde.rstrip() + "\n\n" + texte_bloc + "\n"
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(nouveau, encoding="utf-8")
    print(f"  ✓ {chemin} mis à jour ({len(marche)} qui marche, {len(echoue)} qui nuit).")


def cmd_bilan(a) -> int:
    mesurees = [l for l in lire() if l["verdict"]]
    par_type: dict[str, Counter] = defaultdict(Counter)
    for l in mesurees:
        par_type[l["type"]][l["verdict"]] += 1

    # Un apprentissage exige au moins 3 mesures jugeables du même type, et
    # une majorité nette. En dessous, c'est du bruit : on ne conclut pas.
    apprentissages = []
    for type_, c in par_type.items():
        jugeables = c["gain"] + c["neutre"] + c["perte"]
        if jugeables < 3:
            continue
        if c["gain"] / jugeables >= 0.6:
            apprentissages.append(("marche", type_, c, jugeables))
        elif c["perte"] / jugeables >= 0.4:
            apprentissages.append(("echoue", type_, c, jugeables))

    if getattr(a, "ecrire", False):
        memoire = Path(a.memoire)
        if not memoire.is_absolute():
            memoire = racine_projet() / memoire
        ecrire_apprentissages(memoire, apprentissages, len(mesurees))
        skill_projet = lire_valeur("apprentissage.skill_projet")
        if skill_projet:
            from retours import injecter_regle
            for x in apprentissages:
                statut = injecter_regle(skill_projet, regle_de(*x)[2:], f"mesure J+28, bilan du "
                                        f"{dt.date.today().isoformat()}", cle=f"mesure-{x[1]}")
                print(f"  · {x[1]} → {statut}")

    if a.json:
        print(json.dumps({"par_type": {t: dict(c) for t, c in par_type.items()},
                          "apprentissages": [{"sens": s, "type": t, "jugeables": j, **dict(c)}
                                             for s, t, c, j in apprentissages]},
                         ensure_ascii=False, indent=1))
        return 0

    if not mesurees:
        print("  Aucune modification mesurée pour l'instant.")
        return 0
    print(f"  {len(mesurees)} modification(s) mesurée(s)\n")
    print(f"  {'type':<20}{'gain':>6}{'neutre':>8}{'perte':>7}{'insuff.':>9}")
    for type_, c in sorted(par_type.items()):
        print(f"  {type_:<20}{c['gain']:>6}{c['neutre']:>8}{c['perte']:>7}{c['insuffisant']:>9}")
    if apprentissages:
        print("\n  À reporter dans memoire/apprentissages.md :")
        for sens, type_, c, j in apprentissages:
            libelle = "fonctionne" if sens == "marche" else "nuit souvent"
            print(f"   · « {type_} » {libelle} sur ce site ({c['gain']} gains, {c['perte']} pertes sur {j})")
    return 0


def cmd_en_mesure(a) -> int:
    """Code 1 si l'URL a une modification non mesurée de moins de `delai_jours` jours."""
    delai = int(reglages()["delai_jours"])
    cle = a.url.strip().rstrip("/").lower()
    aujourd_hui = dt.date.today()
    for l in reversed(lire()):
        if l["url"].strip().rstrip("/").lower() != cle or l["verdict"]:
            continue
        try:
            jour = dt.date.fromisoformat(l["date"])
        except ValueError:
            continue
        fin = jour + dt.timedelta(days=delai)
        if fin > aujourd_hui:
            print(f"  {a.url} est en mesure jusqu'au {fin.isoformat()} (#{l['id']}, {l['type']}) : "
                  "aucune conclusion sur cette page, aucune autre modification avant.")
            return 1
    print(f"  {a.url} : aucune mesure en cours.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Journal et mesure des modifications SEO")
    sp = p.add_subparsers(dest="commande", required=True)

    aj = sp.add_parser("ajouter")
    aj.add_argument("--url", required=True)
    aj.add_argument("--type", required=True, choices=TYPES)
    aj.add_argument("--requete")
    aj.add_argument("--avant")
    aj.add_argument("--apres")
    aj.add_argument("--clics", type=float)
    aj.add_argument("--impressions", type=float)
    aj.add_argument("--position", type=float)
    aj.add_argument("--ctr", type=float)
    aj.add_argument("--note")
    aj.add_argument("--auto", action="store_true", help="relever la situation de départ dans Search Console")

    e = sp.add_parser("echeances")
    e.add_argument("--json", action="store_true")

    m = sp.add_parser("mesurer")
    m.add_argument("--id", required=True, type=int)
    m.add_argument("--clics", type=float)
    m.add_argument("--impressions", type=float)
    m.add_argument("--position", type=float)
    m.add_argument("--ctr", type=float)
    m.add_argument("--temoin", type=float, help="variation des clics des pages non modifiées, en %%")
    m.add_argument("--auto", action="store_true", help="relever les chiffres et le témoin dans Search Console")

    mt = sp.add_parser("mesurer-tout")
    mt.add_argument("--auto", action="store_true")

    sp.add_parser("a-annuler")
    b = sp.add_parser("bilan")
    b.add_argument("--json", action="store_true")
    b.add_argument("--ecrire", action="store_true",
                   help="écrire les apprentissages dans memoire/apprentissages.md (bloc automatique)")
    b.add_argument("--memoire", default="memoire/apprentissages.md")

    em = sp.add_parser("en-mesure")
    em.add_argument("--url", required=True)

    charger_env()
    a = p.parse_args()
    return {"ajouter": cmd_ajouter, "echeances": cmd_echeances, "mesurer": cmd_mesurer,
            "mesurer-tout": cmd_mesurer_tout, "en-mesure": cmd_en_mesure,
            "a-annuler": cmd_a_annuler, "bilan": cmd_bilan}[a.commande](a)


if __name__ == "__main__":
    sys.exit(main())
