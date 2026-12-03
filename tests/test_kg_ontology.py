"""The ontology terms the Tastant KG needs: absence and receptor claims, the
database-record evidence type, the showcase axiom."""
import pathlib, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"; OBO = "http://purl.obolibrary.org/obo/"
def T(l): return rdflib.URIRef(TasteO + l)
def graph():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml"); return g

def test_absence_and_receptor_claim_classes_sit_under_taste_claim():
    g = graph()
    for l in ("0000432", "0000433"):
        assert (T(l), RDFS.subClassOf, T("0000440")) in g, l
    for l in ("0000434", "0000435"):
        assert (T(l), RDFS.subClassOf, T("0000433")) in g, l
    assert (T("0000432"), RDFS.label, rdflib.Literal("tastant taste absence claim")) in g
    assert (T("0000434"), RDFS.label, rdflib.Literal("receptor activation claim")) in g

def test_database_record_is_a_fifth_evidence_type_mapped_to_eco_imported_information():
    g = graph()
    assert (T("0000245"), RDF.type, T("0000240")) in g
    assert (rdflib.URIRef(OBO + "ECO_0000311"), RDFS.label, None) in g
    m = rdflib.Graph(); m.parse(ROOT / "mappings" / "mappings.ttl", format="turtle")
    skos = rdflib.Namespace("http://www.w3.org/2004/02/skos/core#")
    assert (T("0000245"), skos.closeMatch, rdflib.URIRef(OBO + "ECO_0000311")) in m

def test_receptor_claim_properties_are_typed_with_domains():
    g = graph()
    expect = {"0000608": (OWL.DatatypeProperty, None),
              "0000609": (OWL.ObjectProperty, T("0000433")),
              "0000610": (OWL.DatatypeProperty, T("0000433")),
              "0000611": (OWL.DatatypeProperty, T("0000433")),
              "0000612": (OWL.DatatypeProperty, T("0000433")),
              "0000613": (OWL.ObjectProperty, T("0000027"))}
    for l, (kind, dom) in expect.items():
        assert set(g.objects(T(l), RDF.type)) == {kind}, l
        assert set(g.objects(T(l), RDFS.domain)) == ({dom} if dom else set()), l
    assert set(g.objects(T("0000609"), RDFS.range)) == {rdflib.URIRef(OBO + "SO_0000704")}
    assert set(g.objects(T("0000602"), RDFS.domain)) == {T("0000440")}

def test_tas2r38_diplotype_is_a_diplotype_of_the_tas2r38_gene():
    g = graph()
    found = False
    for r in g.objects(T("0000015"), RDFS.subClassOf):
        if (r, OWL.onProperty, T("0000613")) in g and \
           (r, OWL.someValuesFrom, rdflib.URIRef("https://identifiers.org/hgnc/9584")) in g:
            found = True
    assert found, "TASTEO:0000015 lacks 'diplotype of gene some TAS2R38'"

def test_evidence_map_knows_database_record():
    import sys; sys.path.insert(0, str(ROOT / "scripts"))
    from hto_common import EVIDENCE
    assert EVIDENCE["database record"] == "0000245"
