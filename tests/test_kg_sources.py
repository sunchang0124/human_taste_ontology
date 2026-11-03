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

def test_sources_tsv_records_the_receptor_source_files_too():
    """The GtoPdb extracts and the ChEMBL fetch are inputs the build reads; they
    carry the same hash, version and licence record as the ChemTastesDB files."""
    by = {r["file"]: r for r in rows()}
    for f in ("gtopdb_taste_interactions.csv", "gtopdb_taste_ligands.csv", "chembl_activities.json"):
        assert f in by, f
    assert "ODbL" in by["gtopdb_taste_interactions.csv"]["licence"] and "2026.3.1" in by["gtopdb_taste_interactions.csv"]["version"]
    assert "CC BY-SA 3.0" in by["chembl_activities.json"]["licence"] and "ChEMBL_37" in by["chembl_activities.json"]["version"]
