#!/usr/bin/env bash
# Fetch the raw inputs of the Tastant KG and record what was fetched.
# ChemTastesDB files are committed (CC BY 4.0, 0.6 MB). The two GtoPdb CSVs
# (14 MB) land in tmp/kg/ and are filtered to the taste genes by
# scripts/kg/gtopdb_extract.py, whose output is what gets committed.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW=data/raw/kg; TMP=tmp/kg; mkdir -p "$RAW" "$TMP"
ZEN="https://zenodo.org/api/records/15051366/files"
for f in ChemTastesDB_database.xlsx ChemTastesDB_references.xlsx ChemTastesDB_readme.pdf; do
  curl -sSL --fail --max-time 120 -o "$RAW/$f" "$ZEN/$f/content"
done
curl -sSL --fail --max-time 300 -o "$TMP/gtopdb_interactions.csv" "https://www.guidetopharmacology.org/DATA/interactions.csv"
curl -sSL --fail --max-time 300 -o "$TMP/gtopdb_ligands.csv" "https://www.guidetopharmacology.org/DATA/ligands.csv"
TODAY=$(date +%Y-%m-%d)
{
  printf 'file\turl\tversion\tlicence\tretrieved\tsha256\n'
  for f in ChemTastesDB_database.xlsx ChemTastesDB_references.xlsx ChemTastesDB_readme.pdf; do
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$f" "https://doi.org/10.5281/zenodo.15051366" "2.1 (2025-03-19)" \
      "CC BY 4.0 (Zenodo metadata; readme text contradicts itself, see spec R6)" "$TODAY" "$(shasum -a 256 "$RAW/$f" | cut -d' ' -f1)"
  done
} > "$RAW/SOURCES.tsv"
head -1 "$TMP/gtopdb_interactions.csv"
echo "wrote $RAW/SOURCES.tsv"
