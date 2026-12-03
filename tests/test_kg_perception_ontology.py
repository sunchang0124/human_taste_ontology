"""The ontology terms the Perception-evidence KG needs: group result claims,
their properties, and the category intensity scale."""
import pathlib, pytest, rdflib
from rdflib.namespace import OWL, RDF, RDFS, XSD
ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"; OBO = "http://purl.obolibrary.org/obo/"
def T(l): return rdflib.URIRef(TasteO + l)

@pytest.fixture(scope="module")
def g():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml"); return g

O, D = OWL.ObjectProperty, OWL.DatatypeProperty
# id: (label, kind, domain, range or None)
PROPS = {
    "0000614": ("reported for group", O, "0000436", T("0000220")),
    "0000615": ("reported in study", O, "0000436", T("0000441")),
    "0000616": ("summary value", D, "0000436", XSD.decimal),
    "0000617": ("summary statistic", D, "0000436", XSD.string),
    "0000618": ("dispersion value", D, "0000436", XSD.decimal),
    "0000619": ("dispersion type", D, "0000436", XSD.string),
    "0000620": ("value unit", D, "0000436", XSD.string),
    "0000621": ("group size", D, "0000220", XSD.integer),
    "0000622": ("source locator", D, "0000436", XSD.string),
    "0000623": ("stimulus form", D, "0000436", XSD.string),
    "0000624": ("measurement method", D, "0000436", XSD.string),
    "0000625": ("mixture agent", O, "0000438", rdflib.URIRef(OBO + "CHEBI_24431")),
    "0000626": ("mixture condition", D, "0000438", XSD.string),
    "0000627": ("claim taster status", O, "0000439", None),
    "0000628": ("threshold kind", D, "0000437", XSD.string),
    "0000629": ("supports rule", O, "0000438", None),
}
CLASSES = {"0000436": "group result claim", "0000437": "group threshold claim",
           "0000438": "group intensity claim", "0000439": "taster status distribution claim",
           "0000306": "category intensity scale", "0000441": "published study report"}

def test_group_result_classes_sit_under_taste_claim(g):
    for l in ("0000437", "0000438", "0000439"):
        assert (T(l), RDFS.subClassOf, T("0000436")) in g, l
    assert (T("0000436"), RDFS.subClassOf, T("0000440")) in g
    assert (T("0000306"), RDFS.subClassOf, T("0000008")) in g

def test_new_properties_have_the_declared_kind_and_domain(g):
    for l, (label, kind, dom, rng) in PROPS.items():
        assert set(g.objects(T(l), RDF.type)) == {kind}, l
        assert set(g.objects(T(l), RDFS.domain)) == {T(dom)}, l
        assert set(g.objects(T(l), RDFS.range)) == ({rng} if rng is not None else set()), l

def test_concentration_properties_now_cover_every_claim(g):
    for l in ("0000606", "0000607"):
        assert set(g.objects(T(l), RDFS.domain)) == {T("0000440")}, l

def test_every_new_term_has_label_definition_and_source(g):
    labels = {**CLASSES, **{l: p[0] for l, p in PROPS.items()}}
    for l, label in labels.items():
        assert (T(l), RDFS.label, rdflib.Literal(label)) in g, l
        assert list(g.objects(T(l), rdflib.URIRef(OBO + "IAO_0000115"))), l
        assert list(g.objects(T(l), rdflib.URIRef(OBO + "IAO_0000119"))), l


def test_published_study_report_is_an_information_entity_not_an_assay(g):
    assert set(g.objects(T("0000441"), RDFS.subClassOf)) == {
        rdflib.URIRef(OBO + "IAO_0000030"),
        rdflib.URIRef("https://w3id.org/sulo/InformationObject"),
    }
