#!/usr/bin/env python3
"""ChemTastesDB -> kg/tastant-chemtastes.ttl (CC BY 4.0).

One TASTEO:0000430 tastant taste claim per (compound, present quality) and one
TASTEO:0000432 tastant taste absence claim per (compound, absent quality), both
read from the `Taste` descriptor (D-K1). Evidence type is TASTEO:0000245 database
record (D-K3); every claim derives from the Zenodo DOI and from each reference
DOI Crossref matched (Task 4). Compound nodes follow D-K4. Offline: reads the
committed caches only."""
from __future__ import annotations
import argparse, collections, pathlib, sys, urllib.parse
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import (AGENTS, CHEMTASTES_DOI, DATABASE_RECORD, EX, KG, OBO, OBOINOWL, PROV, RAW, ROOT, SRC,  # noqa: E402
                       bind_kg, compound_node, describe_agents, hto, load_ids, new_activity)
from hto_common import add_provenance, load_curator  # noqa: E402
from descriptors import UnmappedDescriptor, classify, load_map, tokenise  # noqa: E402
from resolve_compounds import read_chemtastes  # noqa: E402
from resolve_references import load_table, ref_code  # noqa: E402

CHEMICAL_ENTITY = OBO["CHEBI_24431"]


def doi_path(doi: str) -> str:
    """Percent-encode the characters older DOIs contain that an IRI may not (< > etc.)."""
    return urllib.parse.quote(doi, safe=":/;()@=+$,!*'")
CLAIM_CLASS = {"present": "0000430", "absent": "0000432"}


def convert(xlsx: pathlib.Path, ids_path: pathlib.Path, refs_path: pathlib.Path, map_path: pathlib.Path,
            out: pathlib.Path, gap_report: pathlib.Path) -> dict:
    ids, mapping, curator = load_ids(ids_path), load_map(map_path), load_curator()
    dois = {r["code"]: r["doi"] for r in load_table(refs_path) if r["status"] in ("auto", "manual-ok") and r["doi"]}
    g = Graph(); bind_kg(g); describe_agents(g, ("chemtastesdb",))
    activity = new_activity(g, "chemtastes2rdf", curator, [CHEMTASTES_DOI])
    counts = collections.Counter(); skipped = collections.Counter(); status = collections.Counter()
    errors = []
    records_by_node: dict = collections.defaultdict(dict)   # node -> {record id: (name, route, frozenset(pairs))}
    for row in read_chemtastes(xlsx):
        key = row["key"]; local_id = key.split(":")[1]
        try:
            pairs = classify(row["taste"], mapping)
        except UnmappedDescriptor as e:
            errors.append(f"{row['id']} ({row['name']}): unmapped descriptor {e!s} in {row['taste']!r}"); continue
        for tok in [t for t in tokenise(row["taste"]) if mapping.get(t, ("",))[0] == "skip"]:
            skipped[tok] += 1
        idrow = ids.get(key)
        if idrow is None:
            errors.append(f"{row['id']}: not in {ids_path.name}; run scripts/kg/resolve_compounds.py"); continue
        status[idrow.get("cid_status") or "none"] += 1
        node = compound_node(key, ids)
        g.add((node, RDFS.label, Literal(row["name"])))
        if row["smiles"]:
            g.add((node, hto("0000608"), Literal(row["smiles"])))
        g.add((node, DCTERMS.identifier, Literal(f"ChemTastesDB:{local_id}")))
        if row["cid"]:
            g.add((node, OBOINOWL.hasDbXref, Literal(f"PubChem:{row['cid']}")))
        if row["cas"]:
            g.add((node, OBOINOWL.hasDbXref, Literal(f"CAS:{row['cas']}")))
        if not str(node).startswith(str(OBO)):
            g.add((node, RDF.type, CHEMICAL_ENTITY))
        if idrow.get("cid_status") == "ambiguous" and idrow.get("flat_cid"):
            g.add((node, OBOINOWL.hasDbXref, Literal(f"PubChem:{idrow['flat_cid']}")))
            g.add((node, RDFS.comment, Literal(
                f"ChemTastesDB gives this record a SMILES without stereochemistry; PubChem's matching record "
                f"CID {idrow['flat_cid']} has undefined stereocentres and may stand for several isomers, so the "
                f"claims stay on this record-level node (cross-reference only).")))
        records_by_node[node][local_id] = (row["name"], idrow.get("cid_status") or "none", frozenset(pairs))
        codes = [ref_code(t) for t in row["refs"].split(";") if t.strip()]
        statement = f"ChemTastesDB v2.1 record {local_id} ({row['name']}): Taste = {row['taste']}; Class = {row['cls']}; refs = {row['refs']}"
        for quality, polarity in sorted(pairs):
            claim = EX[f"claim/chemtastes/{local_id}/{quality}/{polarity}"]
            g.add((claim, RDF.type, hto(CLAIM_CLASS[polarity])))
            g.add((claim, hto("0000601"), node)); g.add((claim, hto("0000602"), hto(quality)))
            add_provenance(g, claim, statement, DATABASE_RECORD, None)      # writes 0000093 / 0000094 only
            g.add((claim, PROV.wasDerivedFrom, CHEMTASTES_DOI)); g.add((claim, DCTERMS.source, CHEMTASTES_DOI))
            # The record's references are cited (dcterms:references), not claimed as
            # derivation: ChemTastesDB lists them per record, and a record such as
            # "Sweet(8); Non-sweet" cites papers that support only one of its claims.
            for code in codes:
                if code in dois:
                    g.add((claim, DCTERMS.references, URIRef("https://doi.org/" + doi_path(dois[code]))))
            g.add((claim, PROV.wasAttributedTo, AGENTS["chemtastesdb"])); g.add((claim, PROV.wasGeneratedBy, activity))
            counts[polarity] += 1
    if errors:
        print("error:\n  " + "\n  ".join(errors), file=sys.stderr); return {"errors": len(errors)}
    out.parent.mkdir(parents=True, exist_ok=True); g.serialize(destination=out, format="turtle")
    lines = ["# ChemTastesDB conversion: gaps and resolution", "", "Generated by `scripts/kg/chemtastes2rdf.py`.", "",
             "| Claims | Count |", "|---|---|", f"| present | {counts['present']} |", f"| absent | {counts['absent']} |", "",
             "| Compound resolution (cid_status) | Records |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(status.items())]
    lines += ["", "| Descriptor token skipped (not a taste quality) | Occurrences |", "|---|---|"] + \
             [f"| {k} | {v} |" for k, v in skipped.most_common()]
    shared = {n: r for n, r in records_by_node.items() if len(r) > 1}
    conflicting = {n: r for n, r in shared.items() if len({v[2] for v in r.values()}) > 1}
    lines += ["", f"## Compound nodes shared by several records: {len(shared)} ({len(conflicting)} with differing claims)", "",
              "ChemTastesDB assigns the same PubChem CID to some stereoisomer pairs (route `db`); the SMILES route "
              "only merges records whose PubChem record has fully defined stereochemistry. Nodes whose records "
              "disagree on taste:", "",
              "| Node | Records (route): claims |", "|---|---|"]
    for n in sorted(conflicting, key=str):
        cells = "; ".join(f"{rid} {name} ({route}): " + ", ".join(sorted(f"{q}/{pol}" for q, pol in pairs))
                          for rid, (name, route, pairs) in sorted(conflicting[n].items()))
        lines.append(f"| `{n}` | {cells} |")
    gap_report.parent.mkdir(parents=True, exist_ok=True); gap_report.write_text("\n".join(lines) + "\n")
    return {"triples": len(g), **counts, "status": dict(status)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--xlsx", type=pathlib.Path, default=RAW / "ChemTastesDB_database.xlsx")
    ap.add_argument("--ids", type=pathlib.Path, default=SRC / "compound_ids.tsv")
    ap.add_argument("--refs", type=pathlib.Path, default=SRC / "chemtastes_references.tsv")
    ap.add_argument("--map", type=pathlib.Path, default=SRC / "chemtastes_descriptors.tsv")
    ap.add_argument("--out", type=pathlib.Path, default=KG / "tastant-chemtastes.ttl")
    ap.add_argument("--gap-report", type=pathlib.Path, default=ROOT / "docs" / "kg" / "chemtastes-gaps.md")
    a = ap.parse_args()
    r = convert(a.xlsx, a.ids, a.refs, a.map, a.out, a.gap_report)
    if r.get("errors"):
        return 1
    print(f"wrote {a.out}: {r['triples']} triples, {r.get('present', 0)} present and {r.get('absent', 0)} absence claims")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
