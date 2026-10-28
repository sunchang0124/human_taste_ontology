import pathlib, subprocess, sys, rdflib
from rdflib.namespace import OWL, RDF
ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"

def test_no_class_individual_punning():
    """Review focus 5. No IRI in the release is both a class and an individual."""
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml")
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
