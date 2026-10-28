import pathlib, sys
import rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import hto_common as hc  # noqa: E402

def test_source_iri_forms():
    assert str(hc.source_iri("PMID:25381313")) == "https://identifiers.org/pubmed:25381313"
    assert str(hc.source_iri("doi:10.3390/nu15102415")) == "https://doi.org/10.3390/nu15102415"
    assert hc.source_iri("C. Sun 2026-09-18") is None

def test_curie_to_iri_handles_hgnc_and_obo():
    assert str(hc.curie_to_iri("HGNC:9584")) == "https://identifiers.org/hgnc/9584"
    assert str(hc.curie_to_iri("CHEBI:17992")) == "http://purl.obolibrary.org/obo/CHEBI_17992"

def test_add_provenance_writes_prov_only_for_resolvable_sources():
    g = rdflib.Graph(); n = rdflib.URIRef("urn:x")
    hc.add_provenance(g, n, "PMID:1", "0000241", rdflib.URIRef("https://orcid.org/0000-0000-0000-0000"))
    assert (n, hc.PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:1")) in g
    assert (n, hc.PROV.wasAttributedTo, None) in g
    g2 = rdflib.Graph(); hc.add_provenance(g2, n, "someone said so", "0000243", None)
    assert (n, hc.PROV.wasDerivedFrom, None) not in g2
    assert (n, hc.hto("0000093"), rdflib.Literal("someone said so")) in g2
