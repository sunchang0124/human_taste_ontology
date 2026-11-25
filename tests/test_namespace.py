"""HTO terms live under https://w3id.org/hto/ ; imported terms keep their own IRIs."""
import pathlib, sys
import rdflib
from rdflib.namespace import OWL, RDF

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
OLD = "purl.obolibrary.org/obo/" + "HTO_"
OLD_ESCAPED = "obolibrary\\\\.org/obo/" + "HTO_"
SCANNED = ["hto.owl", "hto.obo", "hto.json", "kg", "data/rdf", "queries", "shapes",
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
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl")
    onto = rdflib.URIRef("https://w3id.org/hto/hto.owl")
    assert (onto, RDF.type, OWL.Ontology) in g
    assert (onto, OWL.versionIRI, rdflib.URIRef("https://w3id.org/hto/2026-12-01/hto.owl")) in g


def test_imported_terms_keep_their_iris():
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl")
    for local in ("PATO_0001241", "CHEBI_24431", "IAO_0000030"):
        assert (rdflib.URIRef("http://purl.obolibrary.org/obo/" + local), None, None) in g, local


def test_curie_hto_still_expands():
    import hto_common
    assert hto_common.HTO_NS == "https://w3id.org/hto/HTO_"
    assert str(hto_common.curie_to_iri("HTO:0000111")) == "https://w3id.org/hto/HTO_0000111"
    assert str(hto_common.hto("0000111")) == "https://w3id.org/hto/HTO_0000111"
    assert str(hto_common.curie_to_iri("PATO:0001241")) == "http://purl.obolibrary.org/obo/PATO_0001241"


def test_obo_file_keeps_short_hto_ids():
    text = (ROOT / "hto.obo").read_text()
    assert "\nid: HTO:0000111\n" in text
    assert "idspace: HTO https://w3id.org/hto/HTO_" in text
