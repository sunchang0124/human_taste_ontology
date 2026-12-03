#!/usr/bin/env python3
"""Filter the full Guide to PHARMACOLOGY downloads to the human rows on TasteO's
receptor genes, so what is committed is 0.3 MB and reviewable. The version
comment line is kept as line 1 of each output; receptors2rdf reads it."""
from __future__ import annotations
import argparse, csv, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import RAW, ROOT, hgnc_by_symbol, record_source  # noqa: E402

GTOPDB_LICENCE = "ODbL 1.0 (database) / CC BY-SA 4.0 (contents)"
GTOPDB_DOWNLOAD = "https://www.guidetopharmacology.org/download.jsp"


def read_gtopdb(path: pathlib.Path) -> tuple[str, list[dict], list[str]]:
    with open(path, newline="") as fh:
        version = fh.readline().strip()
        reader = csv.DictReader(fh)
        return version, list(reader), reader.fieldnames


def write_gtopdb(path: pathlib.Path, version: str, fieldnames: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="") as fh:
        fh.write(version + "\n")
        w = csv.DictWriter(fh, fieldnames=fieldnames); w.writeheader(); w.writerows(rows)


def extract(interactions: pathlib.Path, ligands: pathlib.Path, out_dir: pathlib.Path) -> int:
    genes = hgnc_by_symbol()
    v, rows, cols = read_gtopdb(interactions)
    kept = [r for r in rows if r["Target Gene Symbol"] in genes and r["Target Species"] == "Human"]
    ids = {r["Ligand ID"] for r in kept}
    lv, lrows, lcols = read_gtopdb(ligands)
    lkept = [r for r in lrows if r["Ligand ID"] in ids]
    out_dir.mkdir(parents=True, exist_ok=True)
    write_gtopdb(out_dir / "gtopdb_taste_interactions.csv", v, cols, kept)
    write_gtopdb(out_dir / "gtopdb_taste_ligands.csv", lv, lcols, lkept)
    if out_dir == RAW:
        import datetime
        version = v.lstrip('"# ').rstrip('"').replace("GtoPdb Version: ", "")
        retrieved = datetime.date.fromtimestamp(interactions.stat().st_mtime).isoformat()   # download date, not extract date
        for name in ("gtopdb_taste_interactions.csv", "gtopdb_taste_ligands.csv"):
            record_source(out_dir / name, GTOPDB_DOWNLOAD, version, GTOPDB_LICENCE, retrieved=retrieved)
    return len(kept)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--interactions", type=pathlib.Path, default=ROOT / "tmp" / "kg" / "gtopdb_interactions.csv")
    ap.add_argument("--ligands", type=pathlib.Path, default=ROOT / "tmp" / "kg" / "gtopdb_ligands.csv")
    ap.add_argument("--out-dir", type=pathlib.Path, default=RAW)
    a = ap.parse_args()
    n = extract(a.interactions, a.ligands, a.out_dir)
    print(f"kept {n} interactions on TasteO genes -> {a.out_dir}", file=sys.stderr); return 0


if __name__ == "__main__":
    raise SystemExit(main())
