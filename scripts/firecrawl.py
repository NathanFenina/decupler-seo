#!/usr/bin/env python3
"""Firecrawl par l'API, pour les sessions sans connecteur (routines lancées en session neuve).

Clé lue dans l'environnement, jamais dans le dépôt : FIRECRAWL_API_KEY, puis FIRECRAWL_API_KEY_1,
FIRECRAWL_API_KEY_2… Si une clé n'a plus de crédits ou atteint sa limite (402, 429), la suivante prend
le relais. La réponse brute est écrite telle quelle : `serp_concurrents.py --serp-firecrawl` la lit.

    python3 firecrawl.py search "agence seo nice" --limite 5 --pays FR --sortie serp.json
    python3 firecrawl.py scrape https://exemple.fr/page --sortie page.json
"""
from __future__ import annotations

import argparse
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

API = "https://api.firecrawl.dev/v2"
BASCULE = {401, 402, 403, 429}


def cles(env=None) -> list[str]:
    """Les clés disponibles, dans l'ordre : sans suffixe d'abord, puis _1, _2, …"""
    env = os.environ if env is None else env
    trouvees = [env.get("FIRECRAWL_API_KEY", "").strip()]
    suffixes = sorted((k for k in env if k.startswith("FIRECRAWL_API_KEY_") and k[18:].isdigit()),
                      key=lambda k: int(k[18:]))
    trouvees += [env[k].strip() for k in suffixes]
    return [c for c in trouvees if c]


def appeler(chemin: str, corps: dict, cle: str, timeout: int = 90) -> tuple[int, dict]:
    req = urllib.request.Request(f"{API}/{chemin}", data=json.dumps(corps).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {cle}", "Content-Type": "application/json"})
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def executer(chemin: str, corps: dict, env=None, appel=appeler) -> dict:
    disponibles = cles(env)
    if not disponibles:
        raise SystemExit("Aucune clé : ajoutez FIRECRAWL_API_KEY (ou _1, _2) aux variables de l'environnement.")
    dernier = None
    for i, cle in enumerate(disponibles, 1):
        code, rep = appel(chemin, corps, cle)
        if code < 300:
            return rep
        dernier = (code, rep.get("error") or rep)
        if code not in BASCULE:
            break
        print(f"  clé {i} refusée ({code}), essai de la suivante", file=sys.stderr)
    raise SystemExit(f"Firecrawl a refusé la requête : {dernier}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search")
    s.add_argument("requete")
    s.add_argument("--limite", type=int, default=5)
    s.add_argument("--pays", default="", help="code pays, ex. FR, SA, TN")
    s.add_argument("--sortie")
    c = sp.add_parser("scrape")
    c.add_argument("url")
    c.add_argument("--format", default="markdown")
    c.add_argument("--sortie")
    a = p.parse_args(argv)
    if a.cmd == "search":
        corps = {"query": a.requete, "limit": a.limite}
        if a.pays:
            corps["country"] = a.pays.upper()
        rep = executer("search", corps)
    else:
        rep = executer("scrape", {"url": a.url, "formats": [a.format], "onlyMainContent": True})
    texte = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.sortie:
        with open(a.sortie, "w", encoding="utf-8") as f:
            f.write(texte)
        print(f"  écrit : {a.sortie}")
    else:
        print(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
