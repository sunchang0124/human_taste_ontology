#!/usr/bin/env python3
"""Shared pieces for the KG converters under scripts/kg/: paths, source agents
and licences, the compound-node policy (D-K4), the HGNC symbol map, and the
PROV activity writer. Converters import hto_common through this module."""
from __future__ import annotations
import csv, pathlib, sys
from rdflib import Graph, Literal, Namespace, URIRef, RDF, RDFS
from rdflib.namespace import DCTERMS, FOAF, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from hto_common import EX, OBO, PROV, ROOT, bind_all, hto  # noqa: E402,F401

KG = ROOT / "kg"
RAW = ROOT / "data" / "raw" / "kg"
SRC = ROOT / "src" / "kg"
OBOINOWL = Namespace("http://www.geneontology.org/formats/oboInOwl#")
VOID = Namespace("http://rdfs.org/ns/void#")
PUBCHEM = "https://identifiers.org/pubchem.compound:"
CHEMBL_CPD = "https://identifiers.org/chembl.compound:"
CC_BY = URIRef("https://creativecommons.org/licenses/by/4.0/")
CC_BY_SA = URIRef("https://creativecommons.org/licenses/by-sa/4.0/")
CC_BY_SA_3 = URIRef("https://creativecommons.org/licenses/by-sa/3.0/")
ODBL = URIRef("https://opendatacommons.org/licenses/odbl/1-0/")
CHEMTASTES_DOI = URIRef("https://doi.org/10.5281/zenodo.15051366")
CHEMTASTES_PAPER = URIRef("https://doi.org/10.1016/j.fochms.2022.100090")
GTOPDB_HOME = URIRef("https://www.guidetopharmacology.org/")
CHEMBL_HOME = URIRef("https://www.ebi.ac.uk/chembl/")
DATABASE_RECORD = "0000245"
# Copied from data/raw/kg/ChemTastesDB_readme.pdf, "CONDITIONS", reference 1.
CHEMTASTES_CITATION = ("Rojas, C., Ballabio, D., Pacheco Sarmiento, K., Pacheco Jaramillo, E., Mendoza, M., "
                       "& García, F. (2022). ChemTastesDB: A curated database of molecular tastants. "
                       "Food Chemistry: Molecular Sciences, 4, 100090. https://doi.org/10.1016/j.fochms.2022.100090")

AGENTS = {"chemtastesdb": EX["agent/chemtastesdb"], "gtopdb": EX["agent/gtopdb"], "chembl": EX["agent/chembl"]}
_AGENT_META = {
    "chemtastesdb": ("ChemTastesDB", CHEMTASTES_DOI, CC_BY),
    "gtopdb": ("IUPHAR/BPS Guide to PHARMACOLOGY", GTOPDB_HOME, (ODBL, CC_BY_SA)),   # database / contents
    "chembl": ("ChEMBL", CHEMBL_HOME, CC_BY_SA_3),
}


def describe_agents(g: Graph, keys=("chemtastesdb", "gtopdb", "chembl")) -> None:
    for k in keys:
        name, home, lic = _AGENT_META[k]; a = AGENTS[k]
        g.add((a, RDF.type, PROV.Agent)); g.add((a, FOAF.name, Literal(name)))
        g.add((a, FOAF.homepage, home))
        for l in (lic if isinstance(lic, tuple) else (lic,)):
            g.add((a, DCTERMS.license, l))
    if "chemtastesdb" in keys:
        g.add((AGENTS["chemtastesdb"], DCTERMS.bibliographicCitation, Literal(CHEMTASTES_CITATION)))


SOURCES = RAW / "SOURCES.tsv"
SOURCE_COLUMNS = ["file", "url", "version", "licence", "retrieved", "sha256"]


def record_source(file: pathlib.Path, url: str, version: str, licence: str, retrieved: str | None = None) -> None:
    """Upsert one row of data/raw/kg/SOURCES.tsv: every input the build reads is
    listed there with the hash, version and licence it was fetched under."""
    import datetime, hashlib
    rows = []
    if SOURCES.exists():
        with open(SOURCES) as fh:
            rows = [r for r in csv.DictReader(fh, delimiter="\t") if r["file"] != file.name]
    rows.append({"file": file.name, "url": url, "version": version, "licence": licence,
                 "retrieved": retrieved or datetime.date.today().isoformat(),
                 "sha256": hashlib.sha256(file.read_bytes()).hexdigest()})
    with open(SOURCES, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=SOURCE_COLUMNS, delimiter="\t"); w.writeheader(); w.writerows(rows)


def source_retrieved(file_name: str) -> str | None:
    if not SOURCES.exists():
        return None
    with open(SOURCES) as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            if r["file"] == file_name:
                return r["retrieved"]
    return None


def hgnc_by_symbol() -> dict[str, URIRef]:
    """Gene symbol -> identifiers.org IRI, from the labels plan 1 imported."""
    g = Graph(); g.parse(ROOT / "src" / "imports" / "hto_imports.ttl", format="turtle")
    return {str(l): s for s, l in g.subject_objects(RDFS.label)
            if str(s).startswith("https://identifiers.org/hgnc/")}


def load_ids(path: pathlib.Path = SRC / "compound_ids.tsv") -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path) as fh:
        return {r["key"]: r for r in csv.DictReader(fh, delimiter="\t")}


def compound_node(key: str, ids: dict[str, dict], fallback_cid: str = "") -> URIRef:
    """D-K4: ChEBI class IRI if known, else PubChem IRI, else a local node."""
    row = ids.get(key, {})
    chebi = (row.get("chebi") or "").strip()
    cid = (row.get("cid") or "").strip() or fallback_cid.strip()
    if chebi:
        return OBO[chebi.replace(":", "_")]
    if cid.isdigit() and int(cid) > 0:          # GtoPdb writes CID 0 for "no PubChem record"
        return URIRef(PUBCHEM + cid)
    source, local = key.split(":", 1)
    return EX[f"compound/{source}/{local}"]


def new_activity(g: Graph, script: str, curator: URIRef | None, used: list[URIRef]) -> URIRef:
    act = EX[f"activity/{script}"]
    g.add((act, RDF.type, PROV.Activity))
    if curator is not None:
        g.add((act, PROV.wasAssociatedWith, curator))
    for u in used:
        g.add((act, PROV.used, u))
    return act


def bind_kg(g: Graph) -> None:
    bind_all(g); g.bind("oboInOwl", OBOINOWL); g.bind("void", VOID); g.bind("foaf", FOAF); g.bind("xsd", XSD)
