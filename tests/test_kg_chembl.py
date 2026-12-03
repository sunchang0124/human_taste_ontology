import json, pathlib, sys, rdflib
from rdflib.namespace import RDF
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
TasteO = "https://w3id.org/tasteo/TASTEO_"; PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
def T(l): return rdflib.URIRef(TasteO + l)

def activities_json(tmp_path, acts):
    d = {"chembl_version": "ChEMBL_37", "fetched": "2026-11-03", "activities": acts,
         "molecules": {"CHEMBL4524588": {"inchikey": "IPCRBOOJBPETMF-UHFFFAOYSA-N", "pref_name": None}},
         "documents": {"CHEMBL4419120": {"pubmed_id": None, "doi": None, "title": "patent"},
                       "CHEMBL1148466": {"pubmed_id": 20605094, "doi": "10.1/x", "title": "paper"}}}
    p = tmp_path / "chembl.json"; p.write_text(json.dumps(d)); return p

def act(**kw):
    base = {"activity_id": 1, "molecule_chembl_id": "CHEMBL4524588", "target_chembl_id": "CHEMBL4523248", "standard_type": "EC50",
            "standard_relation": "=", "standard_value": "15000.0", "standard_units": "nM", "pchembl_value": "4.82",
            "document_chembl_id": "CHEMBL4419120", "assay_chembl_id": "CHEMBL4419136",
            "assay_description": "Activity at human TAS2R38 expressed in HEK-293T cells assessed as calcium response"}
    base.update(kw); return base

def run(tmp_path, acts, ids=None):
    from chembl_claims import convert_chembl
    from kg_common import hgnc_by_symbol, bind_kg
    g = rdflib.Graph(); bind_kg(g)
    n = convert_chembl(activities_json(tmp_path, acts), ROOT / "src/kg/chembl_targets.tsv", ids or {}, hgnc_by_symbol(), g, None)
    return n, g

def test_ec50_row_is_an_activation_claim_with_pchembl_potency(tmp_path):
    n, g = run(tmp_path, [act()])
    c = rdflib.URIRef("https://w3id.org/tasteo/data/claim/chembl/1"); assert n == 1
    assert (c, RDF.type, T("0000434")) in g
    assert (c, T("0000609"), rdflib.URIRef("https://identifiers.org/hgnc/9584")) in g
    assert (c, T("0000611"), rdflib.Literal("4.82", datatype=rdflib.XSD.decimal)) in g
    assert (c, T("0000612"), rdflib.Literal("pEC50")) in g
    assert (c, T("0000601"), rdflib.URIRef("https://identifiers.org/chembl.compound:CHEMBL4524588")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://www.ebi.ac.uk/chembl/document_report_card/CHEMBL4419120")) in g
    assert (c, PROV.wasAttributedTo, rdflib.URIRef("https://w3id.org/tasteo/data/agent/chembl")) in g

def test_ic50_row_is_inhibition_and_pubmed_document_adds_pmid(tmp_path):
    _, g = run(tmp_path, [act(activity_id=2, standard_type="IC50", document_chembl_id="CHEMBL1148466")])
    c = rdflib.URIRef("https://w3id.org/tasteo/data/claim/chembl/2")
    assert (c, RDF.type, T("0000435")) in g and (c, T("0000612"), rdflib.Literal("pIC50")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:20605094")) in g

def test_bounded_relation_marks_potency_type(tmp_path):
    """Review focus 5."""
    _, g = run(tmp_path, [act(activity_id=3, standard_relation=">")])
    assert (rdflib.URIRef("https://w3id.org/tasteo/data/claim/chembl/3"), T("0000612"), rdflib.Literal("pEC50 (bound)")) in g

def test_resolved_molecule_uses_the_chebi_node(tmp_path):
    ids = {"chembl:CHEMBL4524588": {"key": "chembl:CHEMBL4524588", "cid": "2723593", "chebi": "CHEBI:188350"}}
    _, g = run(tmp_path, [act()], ids)
    assert (None, T("0000601"), rdflib.URIRef("http://purl.obolibrary.org/obo/CHEBI_188350")) in g

def test_unknown_target_fails(tmp_path):
    import pytest; from receptors2rdf import ConversionError
    with pytest.raises(ConversionError):
        run(tmp_path, [act(target_chembl_id="CHEMBL9999999")])

def test_targets_table_covers_27_human_taste_receptors():
    import csv
    rows = list(csv.DictReader(open(ROOT / "src/kg/chembl_targets.tsv"), delimiter="\t"))
    assert len(rows) == 27 and all(r["hgnc"].startswith("HGNC:") for r in rows)

def test_shipped_json_is_filtered_to_potency_rows():
    d = json.loads((ROOT / "data/raw/kg/chembl_activities.json").read_text())
    assert d["activities"] and all(a["standard_type"] in ("EC50", "IC50") and a["pchembl_value"] for a in d["activities"])
