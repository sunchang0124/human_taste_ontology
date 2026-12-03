import pathlib, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"
def T(l): return rdflib.URIRef(TasteO + l)
def graph():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml"); return g

def test_new_terms_sit_under_the_right_parents():
    g = graph()
    assert (T("0000126"), RDFS.subClassOf, T("0000120")) in g   # alkaline: candidate
    assert (T("0000163"), RDFS.subClassOf, T("0000140")) in g   # warming: chemesthetic
    assert (T("0000164"), RDFS.subClassOf, T("0000140")) in g   # numbing: chemesthetic
    assert (T("0000422"), RDFS.subClassOf, T("0000420")) in g   # metallic suppression rule

def test_editorial_comment_on_limonoid_bitterness_names_its_source_as_annotation():
    """findings 8.3: the comment's own source must be machine-readable."""
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml")
    hits = [a for a in g.subjects(OWL.annotatedSource, T("0000132"))
            if (a, OWL.annotatedProperty, RDFS.comment) in g
            and (a, rdflib.URIRef("http://purl.obolibrary.org/obo/IAO_0000119"), None) in g]
    assert hits, "rdfs:comment on TASTEO:0000132 carries no axiom-level IAO:0000119"


def test_new_terms_carry_an_elicitor_axiom():
    """Spec 3.5: each added term has at least one mapping or axiom."""
    g = graph()
    elicited_by = T("0000085")
    for l in ("0000126", "0000163", "0000164"):
        fillers = {v for r in g.objects(T(l), RDFS.subClassOf)
                   if (r, OWL.onProperty, elicited_by) in g for v in g.objects(r, OWL.someValuesFrom)}
        assert fillers, f"TASTEO:{l} has no elicited-by-tastant axiom"
