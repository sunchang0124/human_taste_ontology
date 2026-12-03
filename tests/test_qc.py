import pathlib, subprocess, sys, rdflib
from rdflib.namespace import OWL, RDF
ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"

def test_no_class_individual_punning():
    """Review focus 5. No IRI in the release is both a class and an individual."""
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml")
    classes = set(g.subjects(RDF.type, OWL.Class))
    individuals = set(g.subjects(RDF.type, OWL.NamedIndividual))
    both = {str(x) for x in classes & individuals if isinstance(x, rdflib.URIRef)}
    assert not both, f"punned: {sorted(both)}"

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
