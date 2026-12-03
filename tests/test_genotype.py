import pathlib, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"
def T(l): return rdflib.URIRef(TasteO + l)
def graph():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml"); return g

def test_diplotype_hierarchy_and_individuals():
    g = graph()
    assert (T("0000015"), RDFS.subClassOf, T("0000027")) in g
    for l, lab in {"0000031": "PAV", "0000032": "AVI", "0000033": "AAV",
                   "0000034": "PVI", "0000035": "AAI"}.items():
        assert (T(l), RDF.type, T("0000028")) in g and (T(l), RDFS.label, rdflib.Literal(lab)) in g
    assert (T("0000037"), RDF.type, T("0000015")) in g
    assert set(g.objects(T("0000038"), T("0000600"))) == {T("0000031"), T("0000032")}

def test_groups_point_at_individuals_and_classes_without_punning():
    g = graph()
    assert (T("0000224"), T("0000097"), T("0000037")) in g
    assert (T("0000226"), T("0000097"), T("0000039")) in g
    assert (T("0000096"), RDF.type, OWL.AnnotationProperty) in g
    assert (T("0000229"), T("0000096"), T("0000014")) in g
    for l in ("0000012", "0000013", "0000014", "0000015"):
        assert (T(l), RDF.type, OWL.NamedIndividual) not in g, f"{l} is still punned"


def test_only_the_five_kim2003_haplotypes_ship():
    """PMID:12595690's abstract reports 'three coding SNPs giving rise to five
    haplotypes'; a sixth (PAI) cannot be hung on that citation."""
    g = graph()
    haplotypes = set(g.subjects(RDF.type, T("0000028")))
    assert len(haplotypes) == 5
    assert T("0000036") not in haplotypes and (T("0000036"), None, None) not in g
