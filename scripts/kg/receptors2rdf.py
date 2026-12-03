#!/usr/bin/env python3
"""GtoPdb (+ ChEMBL, Task 7) -> kg/tastant-receptors.ttl (CC BY-SA 4.0).

One TASTEO:0000433/434/435 receptor ligand claim per source row: compound node per
D-K4 (fallback: PubChem IRI from the ligands file), `claim receptor` = the HGNC
gene IRI plan 1 imported, `ligand action` = the source's own word, potency as
value + type when the source gives one. Evidence type is database record (D-K3);
derivation is each PMID the source lists, else the source's own record page."""
from __future__ import annotations
import argparse, collections, csv, html, json, pathlib, re, sys
from decimal import Decimal
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import (AGENTS, CHEMBL_CPD, DATABASE_RECORD, EX, KG, OBO, OBOINOWL, PROV, RAW, SRC,  # noqa: E402
                       bind_kg, compound_node, describe_agents, hgnc_by_symbol, hto, load_ids, new_activity)
from hto_common import IDENTIFIERS, add_provenance, load_curator  # noqa: E402
from gtopdb_extract import read_gtopdb  # noqa: E402

CHEMICAL_ENTITY = OBO["CHEBI_24431"]
LIGAND_PAGE = "https://www.guidetopharmacology.org/GRAC/LigandDisplayForward?ligandId="
TARGET_PAGE = "https://www.guidetopharmacology.org/GRAC/ObjectDisplayForward?objectId="


class ConversionError(Exception):
    pass


def load_actions(path: pathlib.Path) -> dict[str, str]:
    with open(path) as fh:
        return {r["action"]: r["class"].split(":")[1] for r in csv.DictReader(fh, delimiter="\t")}


def pmids(cell: str) -> list[str]:
    return [p.strip() for p in (cell or "").split("|") if p.strip().isdigit()]


def potency(row: dict) -> tuple[Decimal | None, str]:
    """(value, type). The type says when the value is not a plain measurement:
    '(bound)' when the source's relation is an inequality (review focus 5), and
    '(midpoint of range lo–hi)' when the source gives only a range."""
    units = (row.get("Affinity Units") or "").strip()
    if not units or units == "-":
        return None, ""
    relation = (row.get("Original Affinity Relation") or "").strip()
    bound = f" (bound)" if relation and relation != "=" else ""
    med = (row.get("Affinity Median") or "").strip()
    if med:
        return Decimal(med).quantize(Decimal("0.01")), units + bound
    hi, lo = (row.get("Affinity High") or "").strip(), (row.get("Affinity Low") or "").strip()
    if hi and lo:
        return ((Decimal(hi) + Decimal(lo)) / 2).quantize(Decimal("0.01")), f"{units} (midpoint of range {lo}–{hi}){bound}"
    return None, ""


def action_word(row: dict) -> str:
    """The source's Type, plus its Action when that adds something (positive /
    negative allosteric modulator, partial agonist)."""
    t = (row.get("Type") or "None").strip() or "None"
    a = (row.get("Action") or "").strip()
    if a and a.lower() != t.lower():
        return f"{t.lower()} ({a.lower()})"
    return t.lower()


def plain_name(name: str) -> str:
    """GtoPdb names carry HTML (Ca<sup>2+</sup>, &Delta;<sup>9</sup>-THC); labels do not."""
    return html.unescape(re.sub(r"<[^>]+>", "", name or "")).strip()


def describe_compound(g: Graph, node: URIRef, label: str, xrefs: list[str]) -> None:
    g.add((node, RDFS.label, Literal(plain_name(label))))
    for x in xrefs:
        g.add((node, OBOINOWL.hasDbXref, Literal(x)))
    if not str(node).startswith(str(OBO)):
        g.add((node, RDF.type, CHEMICAL_ENTITY))


def convert_gtopdb(interactions: pathlib.Path, ligands: pathlib.Path, ids: dict, actions: dict[str, str],
                   genes: dict[str, URIRef], g: Graph, curator) -> int:
    version, rows, _ = read_gtopdb(interactions)
    _, lrows, _ = read_gtopdb(ligands)
    lig = {r["Ligand ID"]: r for r in lrows}
    activity = new_activity(g, "receptors2rdf/gtopdb", curator, [URIRef("https://www.guidetopharmacology.org/download.jsp")])
    ver = version.lstrip('"# ').split(" - ")[0].replace("GtoPdb Version: ", "")
    seen: collections.Counter = collections.Counter(); errors = []; n = 0
    for r in rows:
        action = (r.get("Type") or "None").strip() or "None"
        if action not in actions:
            errors.append(f"ligand {r['Ligand ID']} at {r['Target Gene Symbol']}: unknown action {action!r}; add it to receptor_actions.tsv"); continue
        gene = genes.get(r["Target Gene Symbol"])
        if gene is None:
            errors.append(f"{r['Target Gene Symbol']} is not an TasteO receptor gene"); continue
        key = f"gtopdb:{r['Ligand ID']}"; l = lig.get(r["Ligand ID"], {})
        node = compound_node(key, ids, fallback_cid=l.get("PubChem CID", ""))
        cid = (l.get("PubChem CID") or "").strip()
        describe_compound(g, node, r["Ligand"], [f"GtoPdb:{r['Ligand ID']}"] + ([f"PubChem:{cid}"] if cid.isdigit() and int(cid) > 0 else []))
        pair = (r["Ligand ID"], r["Target ID"]); seen[pair] += 1
        claim = EX[f"claim/gtopdb/{pair[0]}/{pair[1]}/{seen[pair]}"]
        g.add((claim, RDF.type, hto(actions[action])))
        g.add((claim, hto("0000601"), node)); g.add((claim, hto("0000609"), gene))
        g.add((claim, hto("0000610"), Literal(action_word(r))))
        val, kind = potency(r)
        if val is not None:
            g.add((claim, hto("0000611"), Literal(str(val), datatype=XSD.decimal))); g.add((claim, hto("0000612"), Literal(kind)))
        stmt = f"GtoPdb {ver}: {plain_name(r['Ligand'])} — {action_word(r)} at {r['Target Gene Symbol']} (human). {html.unescape(r.get('Assay Description') or '')}".strip()
        add_provenance(g, claim, stmt, DATABASE_RECORD, None)
        sources = [URIRef(f"{IDENTIFIERS}pubmed:{p}") for p in pmids(r.get("PubMed ID"))] or [URIRef(LIGAND_PAGE + r["Ligand ID"])]
        for s in sources:
            g.add((claim, PROV.wasDerivedFrom, s)); g.add((claim, DCTERMS.source, s))
        g.add((claim, DCTERMS.source, URIRef(TARGET_PAGE + r["Target ID"])))
        g.add((claim, PROV.wasAttributedTo, AGENTS["gtopdb"])); g.add((claim, PROV.wasGeneratedBy, activity)); n += 1
    if errors:
        raise ConversionError("\n  ".join(errors))
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gtopdb", type=pathlib.Path, default=RAW / "gtopdb_taste_interactions.csv")
    ap.add_argument("--gtopdb-ligands", type=pathlib.Path, default=RAW / "gtopdb_taste_ligands.csv")
    ap.add_argument("--chembl", type=pathlib.Path, default=None, help="chembl_activities.json (Task 7)")
    ap.add_argument("--chembl-targets", type=pathlib.Path, default=SRC / "chembl_targets.tsv")
    ap.add_argument("--ids", type=pathlib.Path, default=SRC / "compound_ids.tsv")
    ap.add_argument("--actions", type=pathlib.Path, default=SRC / "receptor_actions.tsv")
    ap.add_argument("--out", type=pathlib.Path, default=KG / "tastant-receptors.ttl")
    a = ap.parse_args()
    ids, actions, genes, curator = load_ids(a.ids), load_actions(a.actions), hgnc_by_symbol(), load_curator()
    g = Graph(); bind_kg(g); describe_agents(g, ("gtopdb", "chembl") if a.chembl else ("gtopdb",))
    try:
        n = convert_gtopdb(a.gtopdb, a.gtopdb_ligands, ids, actions, genes, g, curator)
        m = 0
        if a.chembl:
            from chembl_claims import convert_chembl   # Task 7
            m = convert_chembl(a.chembl, a.chembl_targets, ids, genes, g, curator)
    except ConversionError as e:
        print(f"error:\n  {e}", file=sys.stderr); return 1
    a.out.parent.mkdir(parents=True, exist_ok=True); g.serialize(destination=a.out, format="turtle")
    print(f"wrote {a.out}: {len(g)} triples, {n} GtoPdb claims, {m} ChEMBL claims"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
