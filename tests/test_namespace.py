"""TasteO terms live under https://w3id.org/tasteo/ ; imported terms keep their own IRIs."""
import pathlib, sys
import rdflib
from rdflib.namespace import OWL, RDF

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
OLD = "purl.obolibrary.org/obo/" + "HTO_"
OLD_ESCAPED = "obolibrary\\\\.org/obo/" + "HTO_"
SCANNED = ["tasteo.owl", "tasteo.obo", "tasteo.json", "kg", "data/rdf", "queries", "shapes",
           "mappings", "scripts", "src", "tests", "Makefile", "README.md"]


def _files():
    for name in SCANNED:
        p = ROOT / name
        for f in ([p] if p.is_file() else sorted(p.rglob("*"))):
            if f.is_file() and "__pycache__" not in f.parts and f.suffix not in (".pyc", ".jar"):
                yield f


def test_no_obo_hto_iri_remains_anywhere():
    bad = []
    for f in _files():
        text = f.read_text(errors="ignore")
        if OLD in text or OLD_ESCAPED in text or "obo:" + "HTO_" in text or "obo/" + "hto" in text:
            bad.append(str(f.relative_to(ROOT)))
    assert not bad, bad


def test_ontology_and_version_iri():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl")
    onto = rdflib.URIRef("https://w3id.org/tasteo/")
    assert (onto, RDF.type, OWL.Ontology) in g
    assert (onto, OWL.versionIRI, rdflib.URIRef("https://w3id.org/tasteo/2.1.0")) in g


def test_imported_terms_keep_their_iris():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl")
    for local in ("PATO_0001241", "CHEBI_24431", "IAO_0000030"):
        assert (rdflib.URIRef("http://purl.obolibrary.org/obo/" + local), None, None) in g, local


def test_curie_hto_still_expands():
    import hto_common
    assert hto_common.HTO_NS == "https://w3id.org/tasteo/TASTEO_"
    assert str(hto_common.curie_to_iri("TASTEO:0000111")) == "https://w3id.org/tasteo/TASTEO_0000111"
    assert str(hto_common.hto("0000111")) == "https://w3id.org/tasteo/TASTEO_0000111"
    assert str(hto_common.curie_to_iri("PATO:0001241")) == "http://purl.obolibrary.org/obo/PATO_0001241"


def test_obo_file_keeps_short_hto_ids():
    text = (ROOT / "tasteo.obo").read_text()
    assert "\nid: TASTEO:0000111\n" in text
    assert "idspace: TASTEO https://w3id.org/tasteo/TASTEO_" in text


def test_ontology_header_carries_the_metadata_a_fair_checker_reads():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl")
    onto = rdflib.URIRef("https://w3id.org/tasteo/")
    DCT = rdflib.Namespace("http://purl.org/dc/terms/")
    VANN = rdflib.Namespace("http://purl.org/vocab/vann/")
    assert g.value(onto, DCT.license) == rdflib.URIRef("https://creativecommons.org/licenses/by/4.0/")
    assert str(g.value(onto, VANN.preferredNamespaceUri)) == "https://w3id.org/tasteo/"
    assert str(g.value(onto, VANN.preferredNamespacePrefix)) == "tasteo"
    assert str(g.value(onto, OWL.versionInfo)) == "2.1.0"
    assert str(g.value(onto, DCT.created)) == "2026-09-17"
    assert str(g.value(onto, DCT.issued)) == "2026-12-01"
    assert str(g.value(onto, DCT.modified)) == "2026-12-07"
    assert g.value(onto, DCT.creator) == rdflib.URIRef("https://orcid.org/0000-0001-8325-8848")
    assert "Human Taste Ontology" in str(g.value(onto, DCT.title))
    assert g.value(onto, DCT.description) is not None
    assert "https://w3id.org/tasteo/" in str(g.value(onto, DCT.bibliographicCitation))
