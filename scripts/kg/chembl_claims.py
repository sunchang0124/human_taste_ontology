#!/usr/bin/env python3
"""ChEMBL potency rows -> receptor ligand claims, appended to the GtoPdb graph by
receptors2rdf.py. EC50 = activation, IC50 = inhibition; pChEMBL is the potency;
an inequality relation marks the type as a bound (review focus 5)."""
from __future__ import annotations
import csv, json, pathlib, sys
from rdflib import Graph, Literal, RDF, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import AGENTS, CHEMBL_CPD, DATABASE_RECORD, EX, PROV, compound_node, hto, new_activity  # noqa: E402
from hto_common import IDENTIFIERS, add_provenance  # noqa: E402
from receptors2rdf import ConversionError, describe_compound  # noqa: E402

DOC_PAGE = "https://www.ebi.ac.uk/chembl/document_report_card/"
CLASS = {"EC50": "0000434", "IC50": "0000435"}
ACTION = {"EC50": "agonist (EC50)", "IC50": "antagonist (IC50)"}


def convert_chembl(json_path: pathlib.Path, targets_path: pathlib.Path, ids: dict, genes: dict, g: Graph, curator) -> int:
    d = json.loads(pathlib.Path(json_path).read_text())
    with open(targets_path) as fh:
        targets = {r["target_chembl_id"]: r for r in csv.DictReader(fh, delimiter="\t")}
    for t in targets.values():
        if t["symbol"] not in genes:
            raise ConversionError(f"chembl_targets.tsv: {t['symbol']} is not an TasteO receptor gene")
    activity = new_activity(g, "receptors2rdf/chembl", curator, [URIRef("https://www.ebi.ac.uk/chembl/")])
    ver = d.get("chembl_version", "ChEMBL"); n = 0; errors = []
    for a in d["activities"]:
        t = targets.get(a["target_chembl_id"])
        if t is None:
            errors.append(f"activity {a['activity_id']}: target {a['target_chembl_id']} not in chembl_targets.tsv"); continue
        if a["standard_type"] not in CLASS:
            continue
        mid = a["molecule_chembl_id"]; key = f"chembl:{mid}"
        node = compound_node(key, ids) if key in ids and (ids[key].get("chebi") or ids[key].get("cid")) else URIRef(CHEMBL_CPD + mid)
        mol = d["molecules"].get(mid) or {}
        describe_compound(g, node, mol.get("pref_name") or mid, [f"ChEMBL:{mid}"])
        claim = EX[f"claim/chembl/{a['activity_id']}"]
        g.add((claim, RDF.type, hto(CLASS[a["standard_type"]])))
        g.add((claim, hto("0000601"), node)); g.add((claim, hto("0000609"), genes[t["symbol"]]))
        g.add((claim, hto("0000610"), Literal(ACTION[a["standard_type"]])))
        kind = f"p{a['standard_type']}" + ("" if (a.get("standard_relation") or "=") == "=" else " (bound)")
        g.add((claim, hto("0000611"), Literal(str(a["pchembl_value"]), datatype=XSD.decimal))); g.add((claim, hto("0000612"), Literal(kind)))
        stmt = (f"{ver} activity {a['activity_id']}: {a['standard_type']} {a.get('standard_relation') or '='} "
                f"{a.get('standard_value')} {a.get('standard_units') or ''} at {t['symbol']}. {a.get('assay_description') or ''}").strip()
        add_provenance(g, claim, stmt, DATABASE_RECORD, None)
        doc = a["document_chembl_id"]; info = d["documents"].get(doc) or {}
        sources = [URIRef(DOC_PAGE + doc)]
        if info.get("pubmed_id"):
            sources.append(URIRef(f"{IDENTIFIERS}pubmed:{info['pubmed_id']}"))
        elif info.get("doi"):
            sources.append(URIRef(f"https://doi.org/{info['doi']}"))
        for s in sources:
            g.add((claim, PROV.wasDerivedFrom, s)); g.add((claim, DCTERMS.source, s))
        g.add((claim, PROV.wasAttributedTo, AGENTS["chembl"])); g.add((claim, PROV.wasGeneratedBy, activity)); n += 1
    if errors:
        raise ConversionError("\n  ".join(errors))
    return n
