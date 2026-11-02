"""Raw KG inputs are committed with the hash and licence they were fetched under."""
import csv, hashlib, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "kg"

def rows():
    with open(RAW / "SOURCES.tsv") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))

def test_sources_tsv_lists_the_three_chemtastes_files():
    names = {r["file"] for r in rows()}
    assert {"ChemTastesDB_database.xlsx", "ChemTastesDB_references.xlsx",
            "ChemTastesDB_readme.pdf"} <= names

def test_every_listed_file_exists_with_the_recorded_hash():
    for r in rows():
        path = RAW / r["file"]
        assert path.exists(), f"{r['file']} missing"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == r["sha256"], f"{r['file']}: hash changed since SOURCES.tsv was written"
        assert r["licence"] and r["url"].startswith("https://") and r["version"]
