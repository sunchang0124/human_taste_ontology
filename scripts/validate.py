#!/usr/bin/env python3
"""Run the competency questions against the ontology, the instance data and the
kg/tastant-*.ttl knowledge-graph files.

A competency question that returns nothing means the ontology cannot answer a
question it was built to answer, so this exits non-zero. The two qc_*.rq
queries are the inverse: they must return nothing.
"""
from __future__ import annotations
import argparse, pathlib
from rdflib import Graph

ROOT = pathlib.Path(__file__).resolve().parent.parent
ONTOLOGY = ROOT / "hto.owl"
DATA = ROOT / "data" / "rdf" / "example.ttl"
MAPPINGS = ROOT / "mappings" / "mappings.ttl"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=pathlib.Path, default=DATA,
                    help="tasting instance graph (default data/rdf/example.ttl)")
    ap.add_argument("--published", type=pathlib.Path,
                    default=ROOT / "data" / "rdf" / "published.ttl",
                    help="literature instance graph (default data/rdf/published.ttl)")
    ap.add_argument("--profiles", type=pathlib.Path,
                    default=ROOT / "data" / "rdf" / "profiles.ttl",
                    help="taste profile instance graph (default data/rdf/profiles.ttl)")
    ap.add_argument("--interactions", type=pathlib.Path,
                    default=ROOT / "data" / "rdf" / "interactions.ttl",
                    help="interaction observation graph (default data/rdf/interactions.ttl)")
    ap.add_argument("--kg", type=pathlib.Path, default=ROOT / "kg",
                    help="directory of tastant-*.ttl knowledge-graph files (default kg/)")
    args = ap.parse_args()

    g = Graph()
    g.parse(ONTOLOGY, format="xml")
    data = args.data
    if data.exists():
        g.parse(data, format="turtle")
    else:
        print(f"note: {data} absent; competency questions over instance data will be empty")

    published = args.published
    if published.exists():
        g.parse(published, format="turtle")

    profiles = args.profiles
    if profiles.exists():
        g.parse(profiles, format="turtle")
    else:
        print(f"note: {profiles} absent; cq09-cq14 will be empty")

    if args.interactions.exists():
        g.parse(args.interactions, format="turtle")
    else:
        print(f"note: {args.interactions} absent; cq12 will be empty")

    kg_files = sorted(args.kg.glob("tastant-*.ttl")) if args.kg.exists() else []
    for f in kg_files:
        g.parse(f, format="turtle")
    if not kg_files:
        print(f"note: no tastant-*.ttl in {args.kg}; cq17-cq20 will be empty")

    # The SSSOM bridge layer, converted by scripts/mappings2rdf.py. cq04, cq05
    # and cq08 join against it; without it they answer a different question.
    if MAPPINGS.exists():
        g.parse(MAPPINGS, format="turtle")
    else:
        print(f"note: {MAPPINGS} absent; run scripts/mappings2rdf.py first")

    failures = 0
    for path in sorted((ROOT / "queries").glob("*.rq")):
        rows = list(g.query(path.read_text()))
        must_be_empty = path.name.startswith("qc_")
        ok = (len(rows) == 0) if must_be_empty else (len(rows) > 0)
        print(f"{'PASS' if ok else 'FAIL'}  {path.name:18s} {len(rows):4d} rows"
              f"{'  (expected none)' if must_be_empty else ''}")
        if not ok:
            failures += 1
            for row in rows[:5]:
                print(f"        {row}")
    print(f"\n{failures} failing")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
