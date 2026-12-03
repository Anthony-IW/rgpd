#!/usr/bin/env python3
"""Extraction des entreprises actives ayant un établissement dans les Bouches-du-Rhône (13)
et de leurs dirigeants, via l'API publique Recherche d'entreprises (api.gouv.fr).

Source : données publiques Sirene (INSEE) et RNE (INPI). Minimisation RGPD :
les dates de naissance et nationalités ne sont pas conservées.

Reprise possible : les résultats déjà téléchargés (data/raw/*.json) sont réutilisés.
"""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error

API = "https://recherche-entreprises.api.gouv.fr/search"
OUT = os.path.join(os.path.dirname(__file__), "..", "data")
RAW = os.path.join(OUT, "raw")
MAX = 10000            # plafond de résultats par requête
PER_PAGE = 25
MIN_INTERVAL = 1 / 6   # l'API autorise 7 requêtes/s
SECTIONS = list("ABCDEFGHIJKLMNOPQRSTU")
_last = 0.0


def get(params):
    global _last
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(40):
        wait = MIN_INTERVAL - (time.time() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.time()
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return None
            time.sleep(min(60, 2 ** attempt))
        except Exception:
            time.sleep(min(60, 2 ** attempt))
    raise RuntimeError("échec : " + url)


def total(params):
    d = get({**params, "per_page": 1, "page": 1})
    return 0 if not d else d["total_results"]


def fetch_all(params, key):
    path = os.path.join(RAW, key + ".json")
    if os.path.exists(path):
        return
    results, page = [], 1
    while True:
        d = get({**params, "per_page": PER_PAGE, "page": page})
        if not d or not d["results"]:
            break
        results.extend(d["results"])
        if page >= d["total_pages"] or page * PER_PAGE >= MAX:
            break
        page += 1
    with open(path, "w") as f:
        json.dump(results, f, ensure_ascii=False)
    print(f"{key}: {len(results)}", flush=True)


def main():
    os.makedirs(RAW, exist_ok=True)
    base = {"departement": "13", "etat_administratif": "A"}
    cp_file = os.path.join(OUT, "codes_postaux_13.json")
    if os.path.exists(cp_file):
        cps = json.load(open(cp_file))
    else:
        cps = {}
        for n in range(13000, 14000):
            cp = str(n)
            t = total({**base, "code_postal": cp})
            if t:
                cps[cp] = t
            if n % 100 == 99:
                print(f"scan codes postaux : {cp} ({len(cps)} trouvés)", flush=True)
        json.dump(cps, open(cp_file, "w"), indent=1)
    print(f"{len(cps)} codes postaux, {sum(cps.values())} correspondances", flush=True)

    for cp, t in sorted(cps.items()):
        p = {**base, "code_postal": cp}
        if t < MAX:
            fetch_all(p, cp)
            continue
        for s in SECTIONS:
            ps = {**p, "section_activite_principale": s}
            ts = total(ps)
            if not ts:
                continue
            if ts >= MAX:
                print(f"ATTENTION {cp}/{s}: {ts} > plafond, tronqué", flush=True)
            fetch_all(ps, f"{cp}_{s}")
    print("TERMINÉ", flush=True)


if __name__ == "__main__":
    sys.exit(main())
