#!/usr/bin/env python3
"""Describe the KG files in VoID: triples, entities, licence, sources, version."""
from __future__ import annotations
import datetime, pathlib, sys
from rdflib import Graph, Literal, RDF, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import CC_BY, CC_BY_SA, CHEMBL_HOME, CHEMTASTES_DOI, EX, GTOPDB_HOME, KG, VOID, bind_kg  # noqa: E402

RAW_URL = "https://github.com/sunchang0124/human_taste_ontology/raw/main/kg/"
FILES = {
    "tastant-chemtastes.ttl": ("HTO Tastant KG: ChemTastesDB taste claims", CC_BY, [CHEMTASTES_DOI],
                               "Derived from ChemTastesDB v2.1 (Zenodo 10.5281/zenodo.15051366, CC BY 4.0)."),
    "tastant-receptors.ttl": ("HTO Tastant KG: receptor ligand claims", CC_BY_SA, [GTOPDB_HOME, CHEMBL_HOME],
                              "Derived from the IUPHAR/BPS Guide to PHARMACOLOGY (ODbL / CC BY-SA 4.0) and ChEMBL (CC BY-SA 3.0)."),
}


def main(out: pathlib.Path = KG / "void.ttl") -> int:
    v = Graph(); bind_kg(v)
    for name, (title, lic, sources, desc) in FILES.items():
        path = KG / name
        if not path.exists():
            continue
        d = Graph(); d.parse(path, format="turtle")
        ds = EX[f"dataset/{name.removesuffix('.ttl')}"]
        v.add((ds, RDF.type, VOID.Dataset)); v.add((ds, DCTERMS.title, Literal(title))); v.add((ds, DCTERMS.description, Literal(desc)))
        v.add((ds, DCTERMS.license, lic)); v.add((ds, VOID.dataDump, URIRef(RAW_URL + name)))
        v.add((ds, VOID.vocabulary, URIRef("http://purl.obolibrary.org/obo/hto.owl")))
        v.add((ds, VOID.triples, Literal(len(d), datatype=XSD.integer)))
        v.add((ds, VOID.entities, Literal(len(set(d.subjects())), datatype=XSD.integer)))
        v.add((ds, VOID.classes, Literal(len(set(d.objects(None, RDF.type))), datatype=XSD.integer)))
        v.add((ds, VOID.properties, Literal(len(set(d.predicates())), datatype=XSD.integer)))
        v.add((ds, DCTERMS.modified, Literal(datetime.date.today().isoformat(), datatype=XSD.date)))
        for s in sources:
            v.add((ds, DCTERMS.source, s))
    v.serialize(destination=out, format="turtle"); print(f"wrote {out}"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
