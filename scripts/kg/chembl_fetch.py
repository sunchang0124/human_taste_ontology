#!/usr/bin/env python3
"""Fetch ChEMBL activities on the human taste receptors into
data/raw/kg/chembl_activities.json. Keeps EC50/IC50 rows with a pChEMBL value
(D-K6), then the molecules' InChIKeys and the documents' PubMed ids / DOIs."""
from __future__ import annotations
import argparse, csv, datetime, json, pathlib, sys, time, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import RAW, SRC, record_source  # noqa: E402

CHEMBL_LICENCE = "CC BY-SA 3.0"

API = "https://www.ebi.ac.uk/chembl/api/data"
KEEP_TYPES = ("EC50", "IC50")
FIELDS = ("activity_id", "molecule_chembl_id", "target_chembl_id", "standard_type", "standard_relation", "standard_value",
          "standard_units", "pchembl_value", "document_chembl_id", "assay_chembl_id", "assay_description")


def get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "TasteO-kg/0.1", "Accept": "application/json"})
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))


def activities_for(target: str) -> list[dict]:
    out, offset = [], 0
    while True:
        d = get(f"{API}/activity.json?target_chembl_id={target}&limit=1000&offset={offset}")
        out += d["activities"]; offset += 1000
        if offset >= d["page_meta"]["total_count"]:
            return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--targets", type=pathlib.Path, default=SRC / "chembl_targets.tsv")
    ap.add_argument("--out", type=pathlib.Path, default=RAW / "chembl_activities.json")
    a = ap.parse_args()
    targets = [r["target_chembl_id"] for r in csv.DictReader(open(a.targets), delimiter="\t")]
    acts = []
    for t in targets:
        rows = [x for x in activities_for(t) if x["standard_type"] in KEEP_TYPES and x.get("pchembl_value")]
        acts += [{k: x.get(k) for k in FIELDS} for x in rows]
        print(f"  {t}: {len(rows)} potency rows", file=sys.stderr); time.sleep(0.3)
    molecules, documents = {}, {}
    for mid in sorted({x["molecule_chembl_id"] for x in acts}):
        m = get(f"{API}/molecule/{mid}.json"); s = m.get("molecule_structures") or {}
        molecules[mid] = {"inchikey": s.get("standard_inchi_key"), "pref_name": m.get("pref_name")}; time.sleep(0.2)
    for did in sorted({x["document_chembl_id"] for x in acts}):
        d = get(f"{API}/document/{did}.json")
        documents[did] = {"pubmed_id": d.get("pubmed_id"), "doi": d.get("doi"), "title": d.get("title")}; time.sleep(0.2)
    status = get(f"{API}/status.json")
    a.out.write_text(json.dumps({"chembl_version": status["chembl_db_version"], "fetched": datetime.date.today().isoformat(),
                                 "activities": acts, "molecules": molecules, "documents": documents}, indent=1))
    record_source(a.out, f"{API}/activity.json", status["chembl_db_version"], CHEMBL_LICENCE)
    print(f"wrote {a.out}: {len(acts)} activities, {len(molecules)} molecules, {len(documents)} documents", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
