import csv, pathlib, subprocess, sys, rdflib
from rdflib.namespace import RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
HTO = "http://purl.obolibrary.org/obo/HTO_"
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
def T(l): return rdflib.URIRef(HTO + l)
HGNC = "https://identifiers.org/hgnc/"

INTERACTION_COLS = ["Target", "Target ID", "Target Gene Symbol", "Target UniProt ID", "Target Species", "Ligand ID", "Ligand",
                    "Ligand Type", "Type", "Action", "Affinity Units", "Affinity High", "Affinity Median", "Affinity Low",
                    "Assay Description", "PubMed ID"]
def interactions_csv(tmp_path, rows):
    p = tmp_path / "interactions.csv"
    with open(p, "w", newline="") as fh:
        fh.write('"# GtoPdb Version: 2026.3.1 - published: 2026-10-12"\n')
        w = csv.DictWriter(fh, fieldnames=INTERACTION_COLS); w.writeheader(); [w.writerow(r) for r in rows]
    return p
def ligands_csv(tmp_path, rows):
    p = tmp_path / "ligands.csv"
    with open(p, "w", newline="") as fh:
        fh.write('"# GtoPdb Version: 2026.3.1 - published: 2026-10-12"\n')
        w = csv.DictWriter(fh, fieldnames=["Ligand ID", "Name", "PubChem CID", "SMILES", "InChIKey"]); w.writeheader(); [w.writerow(r) for r in rows]
    return p
def row(**kw):
    base = {c: "" for c in INTERACTION_COLS}
    base.update({"Target": "<i>TAS2R38</i>", "Target ID": "682", "Target Gene Symbol": "TAS2R38", "Target Species": "Human",
                 "Ligand ID": "12496", "Ligand": "phenylthiocarbamide", "Type": "Agonist", "Action": "Agonist",
                 "Affinity Units": "pEC50", "Affinity Median": "5.68", "PubMed ID": "15723792"})
    base.update(kw); return base

def test_extract_keeps_only_human_rows_on_hto_genes(tmp_path):
    import gtopdb_extract as ge
    src = interactions_csv(tmp_path, [row(), row(**{"Target Gene Symbol": "ALOX12", "Target ID": "1387"}),
                                      row(**{"Target Species": "Rat"})])
    lig = ligands_csv(tmp_path, [{"Ligand ID": "12496", "Name": "phenylthiocarbamide", "PubChem CID": "676454", "SMILES": "NC(=S)Nc1ccccc1", "InChIKey": "x"},
                                 {"Ligand ID": "1", "Name": "other", "PubChem CID": "2", "SMILES": "C", "InChIKey": "y"}])
    out = tmp_path / "out"; n = ge.extract(src, lig, out)
    kept = (out / "gtopdb_taste_interactions.csv").read_text().splitlines()
    assert kept[0].startswith('"# GtoPdb Version') and len(kept) == 3 and n == 1
    assert len((out / "gtopdb_taste_ligands.csv").read_text().splitlines()) == 3

def convert(tmp_path, rows, ids_text=None):
    inter = interactions_csv(tmp_path, rows)
    lig = ligands_csv(tmp_path, [{"Ligand ID": "12496", "Name": "phenylthiocarbamide", "PubChem CID": "676454", "SMILES": "x", "InChIKey": "y"},
                                 {"Ligand ID": "6792", "Name": "acetazolamide", "PubChem CID": "1986", "SMILES": "x", "InChIKey": "z"}])
    ids = tmp_path / "ids.tsv"
    ids.write_text(ids_text or "key\tname\tcid\tcid_status\tchebi\tchembl\tgtopdb\tinchikey\n"
                   "gtopdb:12496\tphenylthiocarbamide\t676454\tdb\tCHEBI:46261\t\t12496\ty\n")
    out = tmp_path / "r.ttl"
    r = subprocess.run([sys.executable, "scripts/kg/receptors2rdf.py", "--gtopdb", str(inter), "--gtopdb-ligands", str(lig),
                        "--ids", str(ids), "--out", str(out)], cwd=ROOT, capture_output=True, text=True)
    g = rdflib.Graph()
    if out.exists(): g.parse(out, format="turtle")
    return r, g

def test_agonist_row_becomes_an_activation_claim_with_potency(tmp_path):
    r, g = convert(tmp_path, [row()]); assert r.returncode == 0, r.stderr
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/12496/682/1")
    assert (c, RDF.type, T("0000434")) in g
    assert (c, T("0000601"), rdflib.URIRef("http://purl.obolibrary.org/obo/CHEBI_46261")) in g
    assert (c, T("0000609"), rdflib.URIRef(HGNC + "9584")) in g
    assert (c, T("0000610"), rdflib.Literal("agonist")) in g
    assert (c, T("0000611"), rdflib.Literal("5.68", datatype=rdflib.XSD.decimal)) in g
    assert (c, T("0000612"), rdflib.Literal("pEC50")) in g
    assert (c, T("0000094"), T("0000245")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:15723792")) in g
    assert (c, PROV.wasAttributedTo, rdflib.URIRef("https://w3id.org/hto/data/agent/gtopdb")) in g
    assert "2026.3.1" in str(next(g.objects(c, T("0000093"))))

def test_multi_pmid_row_derives_from_each(tmp_path):
    """Review focus 3."""
    _, g = convert(tmp_path, [row(**{"PubMed ID": "15603956|20605094"})])
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/12496/682/1")
    assert {str(o) for o in g.objects(c, PROV.wasDerivedFrom)} >= {"https://identifiers.org/pubmed:15603956", "https://identifiers.org/pubmed:20605094"}

def test_row_without_pmid_derives_from_gtopdb_page(tmp_path):
    _, g = convert(tmp_path, [row(**{"PubMed ID": ""})])
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/12496/682/1")
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://www.guidetopharmacology.org/GRAC/LigandDisplayForward?ligandId=12496")) in g

def test_inhibitor_without_median_uses_high_low_mean_and_two_rows_get_two_claims(tmp_path):
    rows = [row(**{"Target Gene Symbol": "CA4", "Target ID": "2599", "Ligand ID": "6792", "Ligand": "acetazolamide", "Type": "Inhibitor",
                   "Affinity Units": "pKi", "Affinity Median": "", "Affinity High": "7.6", "Affinity Low": "7.1"}),
            row(**{"Target Gene Symbol": "CA4", "Target ID": "2599", "Ligand ID": "6792", "Ligand": "acetazolamide", "Type": "Inhibitor",
                   "Affinity Units": "-", "Affinity Median": ""})]
    r, g = convert(tmp_path, rows); assert r.returncode == 0, r.stderr
    c1 = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/6792/2599/1"); c2 = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/6792/2599/2")
    assert (c1, RDF.type, T("0000435")) in g and (c2, RDF.type, T("0000435")) in g
    assert (c1, T("0000611"), rdflib.Literal("7.35", datatype=rdflib.XSD.decimal)) in g
    assert (c2, T("0000611"), None) not in g and (c2, T("0000612"), None) not in g
    # ligand not in the id cache: PubChem IRI from the ligands file is the fallback
    assert (c1, T("0000601"), rdflib.URIRef("https://identifiers.org/pubchem.compound:1986")) in g

def test_unknown_action_word_fails(tmp_path):
    r, _ = convert(tmp_path, [row(Type="Teleporter")])
    assert r.returncode == 1 and "Teleporter" in r.stderr

def test_shipped_receptor_graph_covers_tas2r38_agonists():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "tastant-receptors.ttl", format="turtle")
    tas2r38 = [c for c in g.subjects(T("0000609"), rdflib.URIRef(HGNC + "9584")) if (c, RDF.type, T("0000434")) in g]
    assert len(tas2r38) >= 5
    assert len(set(g.subjects(RDF.type, T("0000434")))) + len(set(g.subjects(RDF.type, T("0000435")))) >= 200

def test_html_markup_in_gtopdb_names_is_stripped_from_labels(tmp_path):
    r, g = convert(tmp_path, [row(**{"Ligand ID": "6792", "Ligand": "&Delta;<sup>9</sup>-tetrahydrocannabinol"})])
    assert r.returncode == 0, r.stderr
    node = rdflib.URIRef("https://identifiers.org/pubchem.compound:1986")
    assert (node, RDFS.label, rdflib.Literal("Δ9-tetrahydrocannabinol")) in g
