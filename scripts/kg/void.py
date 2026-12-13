#!/usr/bin/env python3
"""Describe the KG files in VoID: triples, entities, licence, sources, version."""
from __future__ import annotations
import csv, json, pathlib, sys
from rdflib import Graph, Literal, RDF, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import (CC_BY, CC_BY_SA, CHEMBL_HOME, CHEMTASTES_DOI, EX, GTOPDB_HOME, KG, ODBL, RAW, VOID,  # noqa: E402
                       bind_kg, source_retrieved)

PUBMED_HOME = URIRef("https://pubmed.ncbi.nlm.nih.gov/")
CC0 = URIRef("https://creativecommons.org/publicdomain/zero/1.0/")
RAW_URL = "https://github.com/sunchang0124/human_taste_ontology/raw/main/kg/"


def source_versions() -> tuple[str, str]:
    """GtoPdb version from the extract's header line, ChEMBL version from the fetch."""
    gt = "unknown"
    p = RAW / "gtopdb_taste_interactions.csv"
    if p.exists():
        with open(p) as fh:
            gt = fh.readline().strip().lstrip('"# ').rstrip('"').replace("GtoPdb Version: ", "")
    ch = "unknown"
    p = RAW / "chembl_activities.json"
    if p.exists():
        ch = json.loads(p.read_text()).get("chembl_version", "unknown")
    return gt, ch


def files() -> dict:
    gt, ch = source_versions()
    return {
        "tastant-chemtastes.ttl": ("TasteO Tastant KG: ChemTastesDB taste claims", (CC_BY,), [CHEMTASTES_DOI],
                                   "Derived from ChemTastesDB v2.1 (published 2025-03-19; Zenodo 10.5281/zenodo.15051366, CC BY 4.0).",
                                   "ChemTastesDB_database.xlsx"),
        "tastant-receptors.ttl": ("TasteO Tastant KG: receptor ligand claims", (ODBL, CC_BY_SA), [GTOPDB_HOME, CHEMBL_HOME],
                                  f"Derived from the IUPHAR/BPS Guide to PHARMACOLOGY {gt} (ODbL 1.0 database, CC BY-SA 4.0 contents) "
                                  f"and {ch} (CC BY-SA 3.0).", "gtopdb_taste_interactions.csv"),
        "perception.ttl": ("TasteO Perception-evidence KG: group results of published human taste studies", (CC_BY,), [PUBMED_HOME],
                           "Thresholds, intensity ratings and PROP taster-status counts read from the tables and text of published "
                           "studies, each value recorded as printed with its locator and checked against the source. "
                           "Extracted facts and TasteO's own curation; no source text.", None),
        "tasting-yeomans2022.ttl": ("TasteO tasting records: Yeomans et al. 2022 (University of Sussex)", (CC_BY,),
                                    [URIRef("https://doi.org/10.25377/sussex.14822634.v1")],
                                    "Individual gLMS intensity ratings of three sodium chloride and three PROP solutions by 236 adults, "
                                    "with the PROP taster status the authors assigned. Converted from the authors' open dataset "
                                    "(CC BY 4.0); age, BMI, sex and questionnaire scores are not converted.", "2026-12-10"),
        "tasting-mennella2014.ttl": ("TasteO tasting records: Mennella et al. 2014 (Monell Chemical Senses Center)", (CC0,),
                                     [URIRef("https://doi.org/10.5061/dryad.1jb04")],
                                     "PROP detection thresholds and TAS2R38 position 49 genotypes of mothers and children. "
                                     "Converted from the authors' open dataset (CC0 1.0); the participant numbers are assigned "
                                     "by the converter and are not the source identifiers.", "2026-12-10"),
    }


def latest_stamp() -> str | None:
    """The latest check date in the curation sheets, so a rebuild without new checks leaves void.ttl unchanged."""
    from published_sheet import load_compounds, read_sheet, sheet_paths
    compounds = load_compounds()
    stamps = [r.checked.rsplit(":", 1)[1] for p in sheet_paths() for r in read_sheet(p, compounds) if r.checked]
    return max(stamps) if stamps else None


def main(out: pathlib.Path = KG / "void.ttl") -> int:
    v = Graph(); bind_kg(v)
    for name, (title, lics, sources, desc, source_file) in files().items():
        path = KG / name
        if not path.exists():
            continue
        d = Graph(); d.parse(path, format="turtle")
        ds = EX[f"dataset/{name.removesuffix('.ttl')}"]
        v.add((ds, RDF.type, VOID.Dataset)); v.add((ds, DCTERMS.title, Literal(title))); v.add((ds, DCTERMS.description, Literal(desc)))
        for lic in lics:
            v.add((ds, DCTERMS.license, lic))
        v.add((ds, VOID.dataDump, URIRef(RAW_URL + name)))
        v.add((ds, VOID.vocabulary, URIRef("https://w3id.org/tasteo/")))
        v.add((ds, VOID.triples, Literal(len(d), datatype=XSD.integer)))
        v.add((ds, VOID.entities, Literal(len(set(d.subjects())), datatype=XSD.integer)))
        v.add((ds, VOID.classes, Literal(len(set(d.objects(None, RDF.type))), datatype=XSD.integer)))
        v.add((ds, VOID.properties, Literal(len(set(d.predicates())), datatype=XSD.integer)))
        # the source retrieval date, so a rebuild without new sources leaves void.ttl unchanged
        if source_file is None:
            modified = latest_stamp()
        elif source_file[:4].isdigit():          # a tasting dataset: the date its source was retrieved
            modified = source_file
        else:
            modified = source_retrieved(source_file)
        v.add((ds, DCTERMS.modified, Literal(modified or "unknown", datatype=XSD.date)))
        for s in sources:
            v.add((ds, DCTERMS.source, s))
    v.serialize(destination=out, format="turtle"); print(f"wrote {out}"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
