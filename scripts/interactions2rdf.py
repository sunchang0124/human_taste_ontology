#!/usr/bin/env python3
"""Convert src/interactions/observations.tsv into instance data: one observation
per cited study, typed by the rule class it instantiates. Rules are classes in
tasteo.owl; observations are data, so the release carries no punned compounds."""
from __future__ import annotations
import argparse, csv, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rdflib import Graph, Literal, RDF, RDFS  # noqa: E402
from hto_common import (EX, EVIDENCE, ROOT, add_provenance, bind_all, curie_to_iri, hto,  # noqa: E402
                        load_curator, template_rows, PMID_RE, DOI_RE)

CHEBI_RE = re.compile(r"^CHEBI:\d+$")


class ObservationError(Exception):
    pass


def known_rules() -> set[str]:
    return {r["ID"].strip() for r in template_rows("interactions.tsv")}


def imported_curies() -> set[str]:
    g = Graph(); g.parse(ROOT / "src" / "imports" / "hto_imports.ttl", format="turtle")
    out = set()
    for s in g.subjects(RDFS.label, None):
        s = str(s)
        if s.startswith("http://purl.obolibrary.org/obo/"):
            out.add(s.rsplit("/", 1)[1].replace("_", ":", 1))
    return out


def convert(tsv: pathlib.Path, out: pathlib.Path) -> int:
    rules, imported, curator = known_rules(), imported_curies(), load_curator()
    g = Graph(); bind_all(g)
    errors, n = [], 0
    with open(tsv) as fh:
        for i, row in enumerate(csv.DictReader(fh, delimiter="\t"), start=2):
            oid = (row.get("observation_id") or "").strip()
            rule = (row.get("rule") or "").strip()
            compounds = [c.strip() for c in (row.get("demonstrated_with") or "").split("|") if c.strip()]
            cond = (row.get("condition") or "").strip()
            ev = (row.get("source_type") or "").strip().lower()
            cit = (row.get("citation") or "").strip()
            bad = False
            if not oid:
                errors.append(f"line {i}: observation_id is empty"); bad = True
            if rule not in rules:
                errors.append(f"line {i}: rule {rule} is not a rule in src/templates/interactions.tsv"); bad = True
            if len(compounds) < 2:
                errors.append(f"line {i}: demonstrated_with needs at least two compounds"); bad = True
            for c in compounds:
                if not CHEBI_RE.match(c) or c not in imported:
                    errors.append(f"line {i}: compound {c} is not an imported CHEBI term"); bad = True
            if not cond:
                errors.append(f"line {i}: condition is empty"); bad = True
            if ev not in EVIDENCE:
                errors.append(f"line {i}: source_type {ev!r} is not one of {', '.join(EVIDENCE)}"); bad = True
            if not (PMID_RE.match(cit) or DOI_RE.match(cit)):
                errors.append(f"line {i}: citation {cit!r} is not a PMID: or doi:"); bad = True
            if bad:
                continue
            node = EX[f"interaction/{oid}"]
            g.add((node, RDF.type, curie_to_iri(rule)))
            for c in compounds:
                g.add((node, hto("0000090"), curie_to_iri(c)))
            g.add((node, hto("0000095"), Literal(cond)))
            add_provenance(g, node, cit, EVIDENCE[ev], curator)
            n += 1
    if errors:
        raise ObservationError("\n".join(errors))
    out.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=out, format="turtle")
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tsv", type=pathlib.Path, nargs="?", default=ROOT / "src/interactions/observations.tsv")
    ap.add_argument("out", type=pathlib.Path, nargs="?", default=ROOT / "data/rdf/interactions.ttl")
    a = ap.parse_args()
    try:
        n = convert(a.tsv, a.out)
    except ObservationError as exc:
        print(f"error: {exc}", file=sys.stderr); return 1
    print(f"wrote {a.out}: {n} interaction observations"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
