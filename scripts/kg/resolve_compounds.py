#!/usr/bin/env python3
"""Resolve compound identifiers for the Tastant KG into src/kg/compound_ids.tsv.

Keys: chemtastes:<id>, gtopdb:<ligand id>, chembl:<molecule id>. A row with a
PubChem CID goes to UniChem (ChEBI, ChEMBL, GtoPdb, InChIKey); a row with only a
SMILES asks PubChem PUG REST for the CID first; a row with only an InChIKey
goes to UniChem by InChIKey. One CID for one SMILES is a match, several is
`ambiguous` (D-K4, review focus 1). Every HTTP call goes through one `http`
callable so tests inject a fake; the cache is the committed output and rows
already in it are never refetched, so the run resumes after interruption."""
from __future__ import annotations
import argparse, csv, json, pathlib, sys, time, urllib.error, urllib.parse, urllib.request
import openpyxl
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import RAW, SRC  # noqa: E402

COLUMNS = ["key", "name", "cid", "cid_status", "chebi", "chembl", "gtopdb", "inchikey", "flat_cid"]
PUBCHEM_STEREO = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/property/UndefinedAtomStereoCount,UndefinedBondStereoCount/JSON"
UNICHEM = "https://www.ebi.ac.uk/unichem/api/v1/compounds"
PUBCHEM_SMILES = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/cids/TXT"
UA = {"User-Agent": "TasteO-kg/0.1 (https://github.com/sunchang0124/human_taste_ontology)"}
SOURCE_SLOT = {7: "chebi", 1: "chembl", 4: "gtopdb"}


def http_default(url: str, data: bytes | None = None, headers: dict | None = None) -> tuple[int, str]:
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})},
                                 method="POST" if data is not None else "GET")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code == 404 or attempt == 2:
                return e.code, e.read().decode(errors="replace")
            time.sleep(2 * (attempt + 1))
        except urllib.error.URLError:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    return 599, ""


def read_chemtastes(xlsx: pathlib.Path) -> list[dict]:
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    ws = wb.worksheets[0]
    it = ws.iter_rows(values_only=True); next(it)
    rows = []
    for r in it:
        if r[0] is None:
            continue
        raw_id = str(r[0]).strip()
        digits = raw_id.rstrip("*^ ").strip()
        def cell(i):
            v = "" if r[i] is None else str(r[i]).strip()
            return "" if v == "*" else v
        rows.append({"id": raw_id, "key": f"chemtastes:{digits.zfill(4)}", "name": cell(1),
                     "cid": cell(2), "cas": cell(3), "smiles": cell(4), "taste": cell(5),
                     "cls": cell(6), "refs": cell(7)})
    return rows


def pubchem_cids_for_smiles(smiles: str, http=http_default) -> list[str]:
    body = urllib.parse.urlencode({"smiles": smiles}).encode()
    status, text = http(PUBCHEM_SMILES, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        return []
    return [l.strip() for l in text.splitlines() if l.strip() and l.strip() != "0"]


def pubchem_undefined_stereo(cid: str, http=http_default) -> int | None:
    """How many stereocentres/stereobonds PubChem leaves undefined on this record.
    ChemTastesDB's SMILES carry no stereochemistry, so a SMILES hit is the flat
    parent record; when that parent has undefined stereo it may stand for
    several isomers (review focus 1). None when PubChem does not answer."""
    status, text = http(PUBCHEM_STEREO, data=urllib.parse.urlencode({"cid": cid}).encode(),
                        headers={"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        return None
    props = ((json.loads(text) or {}).get("PropertyTable") or {}).get("Properties") or []
    if not props:
        return None
    return int(props[0].get("UndefinedAtomStereoCount") or 0) + int(props[0].get("UndefinedBondStereoCount") or 0)


def unichem(kind: str, value: str, http=http_default) -> dict:
    payload = {"type": kind, "compound": str(value)}
    if kind == "sourceID":
        payload["sourceID"] = 22                      # 22 = PubChem in UniChem
    status, text = http(UNICHEM, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    out = {"cid": "", "chebi": "", "chembl": "", "gtopdb": "", "inchikey": ""}
    if status != 200:
        return out
    comps = (json.loads(text) or {}).get("compounds") or []
    if not comps:
        return out
    c = comps[0]
    out["inchikey"] = c.get("standardInchiKey") or ""
    for s in c.get("sources", []):
        cid_ = str(s.get("compoundId", ""))
        if s.get("id") == 22 and not out["cid"]:
            out["cid"] = cid_
        slot = SOURCE_SLOT.get(s.get("id"))
        if slot and not out[slot]:
            out[slot] = cid_ if slot != "chebi" or cid_.startswith("CHEBI:") else f"CHEBI:{cid_}"
    return out


def resolve(rows: list[dict], cache: dict[str, dict], http=http_default, sleep: float = 0.25) -> dict[str, dict]:
    out = dict(cache)
    for row in rows:
        key = row["key"]
        if key in out:
            continue
        cid_in = (row.get("cid") or "").strip()
        if cid_in.isdigit() and int(cid_in) == 0:   # GtoPdb's "no CID" marker
            cid_in = ""
        rec = {"key": key, "name": row.get("name", ""), "cid": cid_in,
               "cid_status": "", "chebi": "", "chembl": "", "gtopdb": "", "inchikey": (row.get("inchikey") or ""),
               "flat_cid": ""}
        if rec["cid"].isdigit():
            rec["cid_status"] = "db"
        elif row.get("smiles"):
            cids = pubchem_cids_for_smiles(row["smiles"], http); time.sleep(sleep)
            if len(cids) == 1:
                undefined = pubchem_undefined_stereo(cids[0], http); time.sleep(sleep)
                if undefined:
                    rec["cid"], rec["cid_status"], rec["flat_cid"] = "", "ambiguous", cids[0]
                else:
                    rec["cid"], rec["cid_status"] = cids[0], "smiles"
            else:
                rec["cid"], rec["cid_status"] = "", ("ambiguous" if len(cids) > 1 else "none")
        else:
            rec["cid_status"] = "none"
        if rec["cid"]:
            u = unichem("sourceID", rec["cid"], http); time.sleep(sleep)
        elif rec["inchikey"]:
            u = unichem("inchikey", rec["inchikey"], http); time.sleep(sleep)
            if u["cid"]:
                rec["cid"], rec["cid_status"] = u["cid"], "inchikey"
        else:
            u = {}
        for k in ("chebi", "chembl", "gtopdb"):
            rec[k] = u.get(k, "")
        rec["inchikey"] = rec["inchikey"] or u.get("inchikey", "")
        out[key] = rec
    return out


def load_cache(path: pathlib.Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path) as fh:
        return {r["key"]: r for r in csv.DictReader(fh, delimiter="\t")}


def save_cache(path: pathlib.Path, cache: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for k in sorted(cache):
            w.writerow(cache[k])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chemtastes", type=pathlib.Path, help="ChemTastesDB_database.xlsx")
    ap.add_argument("--gtopdb-ligands", type=pathlib.Path, help="filtered GtoPdb ligands CSV (Task 6)")
    ap.add_argument("--chembl", type=pathlib.Path, help="chembl_activities.json (Task 7)")
    ap.add_argument("--cache", type=pathlib.Path, default=SRC / "compound_ids.tsv")
    ap.add_argument("--sleep", type=float, default=0.25)
    ap.add_argument("--checkpoint", type=int, default=100, help="save every N new rows")
    ap.add_argument("--redo-status", default="", help="drop cached rows with this cid_status and resolve them again")
    a = ap.parse_args()
    rows: list[dict] = []
    if a.chemtastes:
        rows += [{"key": r["key"], "name": r["name"], "cid": r["cid"], "smiles": r["smiles"], "inchikey": ""}
                 for r in read_chemtastes(a.chemtastes)]
    if a.gtopdb_ligands:
        with open(a.gtopdb_ligands, newline="") as fh:
            next(fh)                                   # "# GtoPdb Version" comment line
            for r in csv.DictReader(fh):
                rows.append({"key": f"gtopdb:{r['Ligand ID']}", "name": r["Name"], "cid": r.get("PubChem CID", ""),
                             "smiles": r.get("SMILES", ""), "inchikey": r.get("InChIKey", "")})
    if a.chembl:
        d = json.loads(a.chembl.read_text())
        for mid, m in d["molecules"].items():
            rows.append({"key": f"chembl:{mid}", "name": m.get("pref_name") or "", "cid": "",
                         "smiles": "", "inchikey": m.get("inchikey") or ""})
    cache = load_cache(a.cache)
    if a.redo_status:
        cache = {k: v for k, v in cache.items() if v.get("cid_status") != a.redo_status}
    todo = [r for r in rows if r["key"] not in cache]
    print(f"{len(rows)} rows, {len(todo)} to resolve", file=sys.stderr)
    for i in range(0, len(todo), a.checkpoint):
        cache = resolve(todo[i:i + a.checkpoint], cache, sleep=a.sleep)
        save_cache(a.cache, cache)
        print(f"  {min(i + a.checkpoint, len(todo))}/{len(todo)}", file=sys.stderr)
    save_cache(a.cache, cache)
    statuses = {}
    for r in cache.values():
        statuses[r["cid_status"]] = statuses.get(r["cid_status"], 0) + 1
    print(f"wrote {a.cache}: {len(cache)} rows; cid_status {statuses}; "
          f"ambiguous-with-flat-cid {sum(1 for r in cache.values() if r.get('flat_cid'))}; "
          f"chebi {sum(1 for r in cache.values() if r['chebi'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
