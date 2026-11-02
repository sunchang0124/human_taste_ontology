import pathlib, subprocess, sys, rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent

_GRAPH = None

def kg_graph():
    """Ontology + both KG files + profiles, parsed once per test session (~90k triples)."""
    global _GRAPH
    if _GRAPH is None:
        g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml")
        for f in ("kg/tastant-chemtastes.ttl", "kg/tastant-receptors.ttl", "data/rdf/profiles.ttl"):
            g.parse(ROOT / f, format="turtle")
        _GRAPH = g
    return _GRAPH

def test_cq17_showcase_reaches_compound_quality_and_groups():
    rows = list(kg_graph().query((ROOT / "queries" / "cq17.rq").read_text()))
    assert rows
    text = " ".join(str(v) for r in rows for v in r if v is not None)
    assert "thiourea bitterness" in text and "PAV/PAV" in text and "AVI/AVI" in text
    # PTC and PROP, by ChEBI IRI: labels differ between the ontology import and the sources
    assert "CHEBI_46261" in text and "CHEBI_8502" in text

def test_cq18_counts_claims_per_quality():
    rows = list(kg_graph().query((ROOT / "queries" / "cq18.rq").read_text()))
    by = {(str(r[0]), str(r[1])): int(r[2]) for r in rows}
    assert by[("bitterness", "present")] > 1500 and by[("sweetness", "present")] > 1200
    assert by[("sweetness", "absent")] > 250

def test_cq19_finds_present_absent_conflicts():
    rows = list(kg_graph().query((ROOT / "queries" / "cq19.rq").read_text()))
    assert rows and all(r[1] is not None for r in rows)

def test_cq20_finds_receptor_evidence_without_a_taste_claim():
    rows = list(kg_graph().query((ROOT / "queries" / "cq20.rq").read_text()))
    assert rows

def test_validate_loads_the_kg_and_passes_every_question():
    r = subprocess.run([sys.executable, "scripts/validate.py"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    for cq in ("cq17", "cq18", "cq19", "cq20"):
        assert f"PASS  {cq}" in r.stdout, r.stdout

def test_void_describes_both_files_with_licences():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "void.ttl", format="turtle")
    void = rdflib.Namespace("http://rdfs.org/ns/void#"); dct = rdflib.Namespace("http://purl.org/dc/terms/")
    ds = list(g.subjects(rdflib.RDF.type, void.Dataset)); assert len(ds) == 2
    lic = {str(o) for d in ds for o in g.objects(d, dct.license)}
    assert lic == {"https://creativecommons.org/licenses/by/4.0/", "https://creativecommons.org/licenses/by-sa/4.0/"}
    assert all(int(next(g.objects(d, void.triples))) > 1000 for d in ds)

def test_metrics_report_kg_rows():
    text = (ROOT / "docs" / "qa" / "metrics.md").read_text()
    assert "Tastant KG" in text and "tastant taste claims" in text and "receptor activation claims" in text
