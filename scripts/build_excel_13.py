#!/usr/bin/env python3
"""Construit data/dirigeants_13.xlsx à partir de data/raw/*.json (voir extract_dirigeants_13.py)."""
import glob, json, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

OUT = os.path.join(os.path.dirname(__file__), "..", "data")

TRANCHES = {"NN": "Non employeur", "00": "0", "01": "1-2", "02": "3-5", "03": "6-9", "11": "10-19",
            "12": "20-49", "21": "50-99", "22": "100-199", "31": "200-249", "32": "250-499",
            "41": "500-999", "42": "1000-1999", "51": "2000-4999", "52": "5000-9999", "53": "10000+"}

entreprises = {}
for path in sorted(glob.glob(os.path.join(OUT, "raw", "*.json"))):
    for r in json.load(open(path)):
        e = entreprises.setdefault(r["siren"], {"r": r, "etabs": {}})
        for et in r.get("matching_etablissements") or []:
            if (et.get("code_postal") or "").startswith("13"):
                e["etabs"][et["siret"]] = et

wb = Workbook()
ws_e = wb.active
ws_e.title = "Entreprises"
ws_d = wb.create_sheet("Dirigeants")
ws_i = wb.create_sheet("À lire - RGPD")

cols_e = ["SIREN", "Nom", "Siège dans le 13", "Adresse du siège", "Établissement(s) dans le 13",
          "Adresse établissement 13", "Commune", "Code NAF", "Catégorie", "Effectif", "Date de création",
          "Nb dirigeants"]
cols_d = ["SIREN", "Entreprise", "Siège dans le 13", "Commune (13)", "Code NAF", "Effectif",
          "Type", "Nom", "Prénoms", "Dénomination (personne morale)", "Qualité"]
ws_e.append(cols_e)
ws_d.append(cols_d)

for siren, e in entreprises.items():
    r, siege = e["r"], e["r"].get("siege") or {}
    in13 = (siege.get("code_postal") or "").startswith("13")
    etabs = list(e["etabs"].values())
    first = siege if in13 else (etabs[0] if etabs else {})
    tranche = TRANCHES.get(siege.get("tranche_effectif_salarie") or "", "")
    dirs = r.get("dirigeants") or []
    ws_e.append([siren, r.get("nom_complet"), "Oui" if in13 else "Non", siege.get("adresse"),
                 len(etabs) or (1 if in13 else 0), first.get("adresse"), first.get("libelle_commune"),
                 r.get("activite_principale"), r.get("categorie_entreprise"), tranche,
                 r.get("date_creation"), len(dirs)])
    for d in dirs:  # minimisation : ni date de naissance ni nationalité
        pm = d.get("type_dirigeant") == "personne morale"
        ws_d.append([siren, r.get("nom_complet"), "Oui" if in13 else "Non", first.get("libelle_commune"),
                     r.get("activite_principale"), tranche, d.get("type_dirigeant"),
                     None if pm else d.get("nom"), None if pm else d.get("prenoms"),
                     d.get("denomination") if pm else None, d.get("qualite")])

for ws in (ws_e, ws_d):
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for i in range(1, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(i)].width = 22

for line in [
    "Source : API Recherche d'entreprises (recherche-entreprises.api.gouv.fr) — données publiques Sirene (INSEE) et RNE (INPI).",
    "Périmètre : entreprises actives ayant au moins un établissement dans les Bouches-du-Rhône (13).",
    "Colonne « Siège dans le 13 » : filtrer sur « Oui » pour ne garder que les entreprises dont le siège est dans le 13.",
    "Minimisation : dates de naissance et nationalités volontairement non conservées.",
    "Les dirigeants ayant demandé la non-diffusion de leurs données n'apparaissent pas.",
    "",
    "Obligations RGPD en cas de prospection :",
    "• Base légale : intérêt légitime (prospection B2B), message en lien avec la fonction de la personne.",
    "• Informer la personne au plus tard lors du premier contact (art. 14) : identité du responsable, finalité, source des données, droits.",
    "• Permettre de s'opposer simplement (lien de désinscription / réponse STOP) et tenir une liste d'opposition.",
    "• Inscrire le traitement au registre ; durée de conservation : 3 ans après le dernier contact (recommandation CNIL).",
    "• E-mail B2B : adresse professionnelle uniquement ; téléphone : vérifier Bloctel si numéro personnel.",
]:
    ws_i.append([line])
ws_i.column_dimensions["A"].width = 140

path = os.path.join(OUT, "dirigeants_13.xlsx")
wb.save(path)
print(f"{len(entreprises)} entreprises, {ws_d.max_row - 1} dirigeants -> {path}")
