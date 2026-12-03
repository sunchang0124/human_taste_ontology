#!/usr/bin/env python3
"""Validate every instance graph against shapes/claims.shacl.ttl.

Shapes target HTO classes. Instance data is typed with the most specific class
(a rule class, HTO:0000434, ...), so before validating we add the superclasses
up to HTO:0000440 from hto.owl (D-K7) instead of running a reasoner. Exit 1 on
any violation; the report names the focus node, path and message."""
from __future__ import annotations
import argparse, pathlib, sys
import rdflib
from rdflib.namespace import RDF, RDFS
from pyshacl import validate

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = rdflib.Namespace("https://w3id.org/tasteo/HTO_")
SH = rdflib.Namespace("http://www.w3.org/ns/shacl#")
ROOT_CLASS = HTO["0000440"]


def default_graphs() -> list[pathlib.Path]:
    return sorted((ROOT / "data" / "rdf").glob("*.ttl")) + sorted((ROOT / "kg").glob("tastant-*.ttl")) \
        + sorted((ROOT / "kg").glob("perception.ttl"))


def add_superclass_types(data: rdflib.Graph, ontology: rdflib.Graph) -> int:
    parents: dict[rdflib.URIRef, set] = {}
    def ancestors(c):
        if c in parents:
            return parents[c]
        out = set()
        for p in ontology.objects(c, RDFS.subClassOf):
            if isinstance(p, rdflib.URIRef):
                out.add(p); out |= ancestors(p)
        parents[c] = out; return out
    typed = set()
    for cls in set(data.objects(None, RDF.type)):
        if not isinstance(cls, rdflib.URIRef):
            continue
        anc = ancestors(cls)
        if ROOT_CLASS in anc or cls == ROOT_CLASS:
            for x in list(data.subjects(RDF.type, cls)):
                for p in anc:
                    if str(p).startswith(str(HTO)):
                        data.add((x, RDF.type, p))
                typed.add(x)
    return len(typed)


def check(graphs: list[pathlib.Path], ontology: pathlib.Path, shapes: pathlib.Path) -> tuple[bool, str, int]:
    onto = rdflib.Graph(); onto.parse(ontology, format="xml")
    data = rdflib.Graph()
    for g in graphs:
        data.parse(g, format="turtle")
    typed = add_superclass_types(data, onto)
    shacl = rdflib.Graph(); shacl.parse(shapes, format="turtle")
    conforms, report_graph, _ = validate(data, shacl_graph=shacl, inference="none", abort_on_first=False, meta_shacl=False)
    lines = []
    for r in report_graph.subjects(RDF.type, SH.ValidationResult):
        focus = report_graph.value(r, SH.focusNode); path = report_graph.value(r, SH.resultPath); msg = report_graph.value(r, SH.resultMessage)
        lines.append(f"  {focus}  path={path}  {msg}")
    return conforms, "\n".join(sorted(lines)), typed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("graphs", nargs="*", type=pathlib.Path)
    ap.add_argument("--ontology", type=pathlib.Path, default=ROOT / "hto.owl")
    ap.add_argument("--shapes", type=pathlib.Path, default=ROOT / "shapes" / "claims.shacl.ttl")
    a = ap.parse_args()
    graphs = a.graphs or default_graphs()
    conforms, report, typed = check(graphs, a.ontology, a.shapes)
    print(f"shacl: {len(graphs)} graphs, {typed} claim nodes typed to their HTO superclasses, conforms: {conforms}")
    if not conforms:
        print(report); return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
