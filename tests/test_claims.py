import pathlib, subprocess, sys, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"; OBO = "http://purl.obolibrary.org/obo/"
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
def T(l): return rdflib.URIRef(TasteO + l)
def graph():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml"); return g

def test_claim_classes_share_a_parent():
    g = graph()
    for l in ("0000400", "0000430", "0000431"):
        assert (T(l), RDFS.subClassOf, T("0000440")) in g
    assert (T("0000440"), RDFS.subClassOf, rdflib.URIRef(OBO + "IAO_0000030")) in g
    assert set(g.objects(T("0000093"), RDFS.domain)) == {T("0000440")}

def test_eco_terms_imported_and_mapped():
    g = graph()
    for l in ("ECO_0000269", "ECO_0000006", "ECO_0000205"):
        assert (rdflib.URIRef(OBO + l), RDFS.label, None) in g
    m = rdflib.Graph(); m.parse(ROOT / "mappings" / "mappings.ttl", format="turtle")
    skos = rdflib.Namespace("http://www.w3.org/2004/02/skos/core#")
    # literature = the cited paper's own data, i.e. experimental evidence used in a
    # manual assertion; ECO:0000033 is for claims traced to a *secondary* reference.
    assert (T("0000241"), skos.closeMatch, rdflib.URIRef(OBO + "ECO_0000269")) in m
    assert (T("0000241"), None, rdflib.URIRef(OBO + "ECO_0000033")) not in m

def test_composition_claim_carries_prov_and_evidence(tmp_path):
    """Review focus 3."""
    prof = tmp_path / "p.csv"; prof.write_text(
        "food_id,food_label,quality,level,phase,taster_group,source_type,source,explained_by\n"
        "FOODON:03306174,grapefruit juice,bitterness,strong,,,literature,PMID:9250119,\n")
    tast = tmp_path / "t.csv"; tast.write_text(
        "food_id,food_label,tastant,source_type,source\n"
        "FOODON:03306174,grapefruit juice,CHEBI:28819,literature,PMID:9250119\n")
    out = tmp_path / "p.ttl"
    r = subprocess.run([sys.executable, "scripts/profile2rdf.py", str(prof), str(out),
                        "--tastants", str(tast), "--gap-report", str(tmp_path / "g.md")],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    g = rdflib.Graph(); g.parse(out, format="turtle")
    claims = list(g.subjects(RDF.type, T("0000431")))
    assert len(claims) == 1
    c = claims[0]
    assert (c, T("0000601"), rdflib.URIRef(OBO + "CHEBI_28819")) in g
    assert (c, T("0000603"), rdflib.URIRef(OBO + "FOODON_03306174")) in g
    assert (c, T("0000094"), T("0000241")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:9250119")) in g
    assert (rdflib.URIRef(OBO + "FOODON_03306174"), T("0000086"), rdflib.URIRef(OBO + "CHEBI_28819")) in g
    entry = next(g.subjects(RDF.type, T("0000400")))
    assert (entry, PROV.wasDerivedFrom, None) in g
