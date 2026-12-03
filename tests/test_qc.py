import json, pathlib, subprocess, sys, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"

def test_class_individual_punning_is_limited_to_generated_descriptors():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml")
    classes = set(g.subjects(RDF.type, OWL.Class))
    individuals = set(g.subjects(RDF.type, OWL.NamedIndividual))
    root = rdflib.URIRef(TasteO + "0000100")
    lexicon = {x for x in g.transitive_subjects(RDFS.subClassOf, root)
               if str(x).startswith(TasteO) and x != root and x in classes
               and (x, OWL.deprecated, rdflib.Literal(True)) not in g}
    descriptors = set(g.subjects(RDF.type, rdflib.URIRef(TasteO + "0000044")))
    assert lexicon and lexicon == descriptors == classes & individuals


def test_descriptor_exports_retain_the_documented_representations():
    graph, = json.loads((ROOT / "tasteo.json").read_text())["graphs"]
    descriptor_type = TasteO + "0000044"
    descriptors = {edge["sub"] for edge in graph["edges"]
                   if edge["pred"] == "type" and edge["obj"] == descriptor_type}
    owl = rdflib.Graph().parse(ROOT / "tasteo.owl", format="xml")
    expected = {str(term) for term in owl.subjects(RDF.type, rdflib.URIRef(descriptor_type))}
    assert descriptors and descriptors == expected
    assert descriptors <= {node["id"] for node in graph["nodes"] if node.get("type") == "CLASS"}
    obo = (ROOT / "tasteo.obo").read_text()
    assert "[Term]\nid: TASTEO:0000114\n" in obo
    assert "[Instance]\nid: TASTEO:0000114\n" not in obo
    assert "Taste descriptors are released as quality terms here" in obo

def test_qc_queries_are_empty_and_metrics_match_the_build(tmp_path):
    r = subprocess.run([sys.executable, "scripts/validate.py"], cwd=ROOT, capture_output=True, text=True)
    assert "PASS  qc_punning.rq" in r.stdout and "PASS  qc_orphan.rq" in r.stdout, r.stdout
    out = tmp_path / "m.md"
    subprocess.run([sys.executable, "scripts/metrics.py", str(out)], cwd=ROOT, check=True)
    assert out.read_text() == (ROOT / "docs" / "qa" / "metrics.md").read_text(), "run `make metrics`"


def test_perception_metrics_count_the_studies_and_countries_in_the_graph():
    """The study class changed from TASTEO:0000017 to TASTEO:0000441 in a review fix and
    the metrics kept counting the old one, so both rows silently read 0."""
    import re, rdflib
    text = (ROOT / "docs" / "qa" / "metrics.md").read_text()
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "perception.ttl", format="turtle")
    studies = set(g.objects(None, rdflib.URIRef("https://w3id.org/tasteo/TASTEO_0000615")))
    assert len(studies) > 0
    assert f"|   with at least one claim in the graph | {len(studies)} |" in text
    m = re.search(r"\| countries \| (\d+) \(", text)
    assert m and int(m.group(1)) > 0
