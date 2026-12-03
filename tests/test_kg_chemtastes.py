import pathlib, subprocess, sys, openpyxl, rdflib
from rdflib.namespace import RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"; OBO = "http://purl.obolibrary.org/obo/"
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#"); DCT = rdflib.Namespace("http://purl.org/dc/terms/")
def T(l): return rdflib.URIRef(TasteO + l)

HEADER = ("ID", "Name", "PubChem CID", "CAS number", "canonical SMILES", "Taste", "Class taste", "Reference_(cod)/[pp]")
ROWS = [("0001", "(-)-Haematoxylin", 320930, "517-28-2", "Oc1cc2c(cc1O)C1c3ccc(c(c3OCC1(O)C2)O)O", "Sweet", "Sweetness", "Arnoldi1995_((-)-1); Acton1976"),
        ("3214", "(-)-Hesperitin", 72281, "520-33-2", "COc1ccc(cc1O)C1CC(=O)c2c(cc(cc2O1)O)O", "Bitter; Sweet", "Multitaste", "Dagan-Wiener2019_(894)"),
        ("3218", "1-Cycloheptene-1-carboxaldehyde oxime", "*", "*", "ON=CC1=CCCCCC1", "Sweet/Bitter", "Multitaste", "Shallenberger1993_[264]"),
        ("0005", "Dup A", 999, "1-1-1", "C", "Sweet; Non-sweet(3)", "Sweetness", "Acton1976"),
        ("0006", "Dup B", 999, "1-1-2", "CC", "Tasteless", "Tastelessness", "Acton1976")]
IDS = ("key\tname\tcid\tcid_status\tchebi\tchembl\tgtopdb\tinchikey\n"
       "chemtastes:0001\t(-)-Haematoxylin\t320930\tdb\t\t\t\t\n"
       "chemtastes:3214\t(-)-Hesperitin\t72281\tdb\tCHEBI:28230\tCHEMBL399121\t\tAIONOLUJZLIMTK-AWEZNQCLSA-N\n"
       "chemtastes:3218\tx\t\tnone\t\t\t\t\n"
       "chemtastes:0005\tDup A\t999\tdb\t\t\t\t\nchemtastes:0006\tDup B\t999\tdb\t\t\t\t\n")
REFS = ("code\tcitation\tdoi\tmatched_title\tyear\tstatus\n"
        "Acton1976\tActon (1976) Science\t10.1126/science.959816\tt\t1976\tauto\n"
        "Arnoldi1995\tArnoldi (1995)\t\t\t\tunmatched\nDagan-Wiener2019\tx\t\t\t\tunmatched\nShallenberger1993\tx\t\t\t\tunmatched\n")

def build(tmp_path, rows=ROWS, ids=IDS, refs=REFS):
    xlsx = tmp_path / "db.xlsx"; wb = openpyxl.Workbook(); ws = wb.active; ws.title = "ChemTastesDB"
    ws.append(HEADER); [ws.append(r) for r in rows]; wb.save(xlsx)
    (tmp_path / "ids.tsv").write_text(ids); (tmp_path / "refs.tsv").write_text(refs)
    out = tmp_path / "kg.ttl"
    r = subprocess.run([sys.executable, "scripts/kg/chemtastes2rdf.py", "--xlsx", str(xlsx), "--ids", str(tmp_path / "ids.tsv"),
                        "--refs", str(tmp_path / "refs.tsv"), "--out", str(out), "--gap-report", str(tmp_path / "gaps.md")],
                       cwd=ROOT, capture_output=True, text=True)
    g = rdflib.Graph()
    if out.exists(): g.parse(out, format="turtle")
    return r, g

def test_one_claim_per_compound_quality_with_absence_class(tmp_path):
    r, g = build(tmp_path); assert r.returncode == 0, r.stderr
    present = set(g.subjects(RDF.type, T("0000430"))); absent = set(g.subjects(RDF.type, T("0000432")))
    assert len(present) == 6 and len(absent) == 2          # sweet; bitter+sweet; sweet+bitter; sweet | non-sweet, tasteless
    c = rdflib.URIRef("https://w3id.org/tasteo/data/claim/chemtastes/0006/0000110/absent")
    assert (c, T("0000602"), T("0000110")) in g

def test_compound_nodes_follow_the_policy(tmp_path):
    _, g = build(tmp_path)
    chebi = rdflib.URIRef(OBO + "CHEBI_28230"); pubchem = rdflib.URIRef("https://identifiers.org/pubchem.compound:320930")
    local = rdflib.URIRef("https://w3id.org/tasteo/data/compound/chemtastes/3218")
    for node in (chebi, pubchem, local):
        assert (None, T("0000601"), node) in g, node
        assert (node, RDFS.label, None) in g and (node, T("0000608"), None) in g
    assert (chebi, RDF.type, rdflib.URIRef(OBO + "CHEBI_24431")) not in g
    assert (local, RDF.type, rdflib.URIRef(OBO + "CHEBI_24431")) in g
    assert (pubchem, rdflib.URIRef("http://www.geneontology.org/formats/oboInOwl#hasDbXref"), rdflib.Literal("CAS:517-28-2")) in g

def test_claims_carry_database_record_evidence_and_sources(tmp_path):
    _, g = build(tmp_path)
    c = rdflib.URIRef("https://w3id.org/tasteo/data/claim/chemtastes/0001/0000111/present")
    assert (c, T("0000094"), T("0000245")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://doi.org/10.5281/zenodo.15051366")) in g
    # the record's references are cited, not claimed as derivation: a record with
    # "Sweet(8); Non-sweet" cites papers that support only one of its two claims
    assert (c, DCT.references, rdflib.URIRef("https://doi.org/10.1126/science.959816")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://doi.org/10.1126/science.959816")) not in g
    assert (c, PROV.wasAttributedTo, rdflib.URIRef("https://w3id.org/tasteo/data/agent/chemtastesdb")) in g
    assert (c, PROV.wasGeneratedBy, None) in g
    stmt = str(next(g.objects(c, T("0000093"))))
    assert "0001" in stmt and "Sweet" in stmt and "Arnoldi1995" in stmt
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:")) not in g

def test_shared_cid_keeps_both_records_claims(tmp_path):
    """Review focus 4."""
    _, g = build(tmp_path)
    node = rdflib.URIRef("https://identifiers.org/pubchem.compound:999")
    claims = set(g.subjects(T("0000601"), node))
    assert {str(c).split("/")[-3] for c in claims} == {"0005", "0006"}
    assert len(claims) == 3

def test_converter_exits_nonzero_on_unmapped_descriptor(tmp_path):
    """Review focus 2."""
    rows = ROWS + [("0009", "Weird", 1, "1", "C", "Chalky", "Miscellaneous", "Acton1976")]
    r, _ = build(tmp_path, rows)
    assert r.returncode == 1 and "chalky" in r.stderr and "0009" in r.stderr

def test_gap_report_lists_skipped_tokens_and_resolution(tmp_path):
    rows = ROWS + [("0010", "Odd", 2, "2", "CC", "Sulphurous; Bitter", "Bitterness", "Acton1976")]
    r, _ = build(tmp_path, rows, IDS + "chemtastes:0010\tOdd\t2\tdb\t\t\t\t\n"); assert r.returncode == 0, r.stderr
    text = (tmp_path / "gaps.md").read_text()
    assert "sulphurous" in text and "none" in text and "db" in text

def test_shipped_graph_is_large_and_well_formed():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "tastant-chemtastes.ttl", format="turtle")
    assert len(set(g.subjects(RDF.type, T("0000430")))) > 3500
    assert len(set(g.objects(None, T("0000601")))) > 3500

def test_doi_with_angle_brackets_is_percent_encoded(tmp_path):
    """Older Wiley DOIs contain < > ; which are not legal in an IRI; the claim
    must still serialise and point at a resolvable https://doi.org/ IRI."""
    refs = REFS + "Wiley2001\tx (2001)\t10.1002/1521-3838(200105)20:1<3::aid-qsar3>3.0.co;2-h\tt\t2001\tauto\n"
    rows = ROWS + [("0011", "Odd", 3, "3", "CCC", "Sweet", "Sweetness", "Wiley2001")]
    r, g = build(tmp_path, rows, IDS + "chemtastes:0011\tOdd\t3\tdb\t\t\t\t\n", refs); assert r.returncode == 0, r.stderr
    c = rdflib.URIRef("https://w3id.org/tasteo/data/claim/chemtastes/0011/0000111/present")
    assert (c, DCT.references, rdflib.URIRef("https://doi.org/10.1002/1521-3838(200105)20:1%3C3::aid-qsar3%3E3.0.co;2-h")) in g


def test_ambiguous_record_gets_a_local_node_linked_to_the_flat_pubchem_record(tmp_path):
    ids = IDS + "chemtastes:0012\tIsomer\t\tambiguous\t\t\t\t\t14558756\n"
    ids = ids.replace("key\tname\tcid\tcid_status\tchebi\tchembl\tgtopdb\tinchikey\n", "key\tname\tcid\tcid_status\tchebi\tchembl\tgtopdb\tinchikey\tflat_cid\n")
    rows = ROWS + [("0012", "Isomer", "*", "*", "OC1CCCCC1O", "Sweet", "Sweetness", "Acton1976")]
    r, g = build(tmp_path, rows, ids); assert r.returncode == 0, r.stderr
    node = rdflib.URIRef("https://w3id.org/tasteo/data/compound/chemtastes/0012")
    assert (None, T("0000601"), node) in g
    assert (node, rdflib.URIRef("http://www.geneontology.org/formats/oboInOwl#hasDbXref"), rdflib.Literal("PubChem:14558756")) in g
    assert any("stereo" in str(o) for o in g.objects(node, RDFS.comment))

def test_gap_report_lists_nodes_shared_by_records_that_disagree(tmp_path):
    rows = ROWS + [("0013", "Dup C", 999, "1-1-3", "CCC", "Bitter", "Bitterness", "Acton1976")]
    r, _ = build(tmp_path, rows, IDS + "chemtastes:0013\tDup C\t999\tdb\t\t\t\t\n"); assert r.returncode == 0, r.stderr
    text = (tmp_path / "gaps.md").read_text()
    assert "pubchem.compound:999" in text and "0005" in text and "0006" in text and "0013" in text

def test_no_smiles_resolved_node_in_the_shipped_graph_carries_conflicting_records():
    """The stereo guard's job: records merged through a stereo-flat SMILES hit must
    not disagree on taste. Shared CIDs that ChemTastesDB itself assigned (db route)
    are the source's own and are listed in docs/kg/chemtastes-gaps.md instead."""
    import csv, collections
    ids = {r["key"]: r for r in csv.DictReader(open(ROOT / "src/kg/compound_ids.tsv"), delimiter="\t")}
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "tastant-chemtastes.ttl", format="turtle")
    by_node = collections.defaultdict(lambda: collections.defaultdict(set))
    for claim, node in g.subject_objects(T("0000601")):
        rec = str(claim).split("/")[-3]; pol = str(claim).split("/")[-1]; q = str(claim).split("/")[-2]
        by_node[node][rec].add((q, pol))
    bad = []
    for node, recs in by_node.items():
        if len(recs) < 2 or len({frozenset(v) for v in recs.values()}) < 2:
            continue
        routes = {ids[f"chemtastes:{rec}"]["cid_status"] for rec in recs}
        if "smiles" in routes:
            bad.append((str(node), sorted(recs)))
    assert not bad, bad[:5]
