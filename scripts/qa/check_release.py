#!/usr/bin/env python3
"""Check the released tasting model and prepare its OWL reasoning input."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from rdflib import Graph, OWL, RDF, RDFS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hto_common import ROOT, SULO, hto  # noqa: E402


def tasting_violations(ontology: Graph, data: Graph) -> list[str]:
    failures = []
    for local in ("0000001", "0000042", "0000005", "0000043"):
        if (None, RDF.type, hto(local)) not in data:
            failures.append(f"release example must contain instances of {hto(local)}")
    classes = set(ontology.subjects(RDF.type, OWL.Class))
    descriptor_codes = (classes & set(ontology.subjects(RDF.type, OWL.NamedIndividual))
                        & set(ontology.subjects(RDF.type, hto("0000044"))))
    predicates = {RDF.type, RDFS.label, SULO.hasParticipant, SULO.isFeatureOf,
                  SULO.hasDirectPart, SULO.precedes, SULO.refersTo, SULO.hasValue}
    for subject, predicate, obj in data:
        if predicate not in predicates:
            failures.append(f"{subject}: {predicate} is outside the canonical tasting predicates")
        if subject in classes:
            failures.append(f"{subject}: class IRI used as a tasting-data subject")
        if obj in classes and predicate != RDF.type:
            if not (obj in descriptor_codes and predicate == SULO.refersTo
                    and (subject, RDF.type, hto("0000005")) in data):
                failures.append(f"{subject} {predicate} {obj}: unexpected class IRI used as an individual")

    return sorted(failures)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ontology", type=Path, default=ROOT / "tasteo.owl")
    parser.add_argument("--tasting", type=Path, default=ROOT / "data/rdf/example.ttl")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    ontology = Graph().parse(args.ontology, format="xml")
    data = Graph().parse(args.tasting, format="turtle")
    failures = tasting_violations(ontology, data)
    if failures:
        for failure in failures:
            print(f"release: {failure}", file=sys.stderr)
        return 1

    # Load schema and assertions together so the OWL parser sees TasteO property
    # declarations when it interprets the tasting data.
    (ontology + data).serialize(args.output, format="xml")
    print("Release tasting data passes SULO predicate and descriptor-IRI checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
