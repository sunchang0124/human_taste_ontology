import pathlib, subprocess, sys, rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent

_GRAPH = None

def kg_graph():
    """Ontology + the three KG files + profiles, parsed once per test session (~90k triples)."""
    global _GRAPH
    if _GRAPH is None:
        g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml")
        for f in ("kg/tastant-chemtastes.ttl", "kg/tastant-receptors.ttl", "kg/perception.ttl", "data/rdf/profiles.ttl"):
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
    for cq in ("cq17", "cq18", "cq19", "cq20", "cq21", "cq22", "cq23", "cq24"):
        assert f"PASS  {cq}" in r.stdout, r.stdout

def test_void_describes_both_files_with_licences():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "void.ttl", format="turtle")
    void = rdflib.Namespace("http://rdfs.org/ns/void#"); dct = rdflib.Namespace("http://purl.org/dc/terms/")
    ds = list(g.subjects(rdflib.RDF.type, void.Dataset)); assert len(ds) == 3
    lic = {str(o) for d in ds for o in g.objects(d, dct.license)}
    assert lic == {"https://creativecommons.org/licenses/by/4.0/", "https://creativecommons.org/licenses/by-sa/4.0/",
                   "https://opendatacommons.org/licenses/odbl/1-0/"}      # ODbL: the Guide's database licence
    assert all(int(next(g.objects(d, void.triples))) > 1000 for d in ds)

def test_metrics_report_kg_rows():
    text = (ROOT / "docs" / "qa" / "metrics.md").read_text()
    assert "Tastant KG" in text and "tastant taste claims" in text and "receptor activation claims" in text

def test_void_names_source_versions_and_the_odbl_licence_and_is_date_stable():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "void.ttl", format="turtle")
    dct = rdflib.Namespace("http://purl.org/dc/terms/")
    receptors = rdflib.URIRef("https://w3id.org/tasteo/data/dataset/tastant-receptors")
    lic = {str(o) for o in g.objects(receptors, dct.license)}
    assert "https://opendatacommons.org/licenses/odbl/1-0/" in lic and "https://creativecommons.org/licenses/by-sa/4.0/" in lic
    text = " ".join(str(o) for o in g.objects(receptors, dct.description))
    assert "2026.3.1" in text and "ChEMBL_37" in text
    chem = rdflib.URIRef("https://w3id.org/tasteo/data/dataset/tastant-chemtastes")
    assert str(g.value(chem, dct.modified)) == "2026-11-02"   # the retrieval date from SOURCES.tsv, not today


# --- Perception-evidence KG (cq21-cq24) ---
def _rows(name):
    return list(kg_graph().query((ROOT / "queries" / f"{name}.rq").read_text()))

def test_cq21_joins_receptor_activation_to_group_results_by_diplotype():
    rows = _rows("cq21"); assert rows
    compounds = {str(r.compound) for r in rows}
    assert compounds <= {"http://purl.obolibrary.org/obo/CHEBI_8502", "http://purl.obolibrary.org/obo/CHEBI_46261"}
    g = kg_graph(); hto = "https://w3id.org/tasteo/TASTEO_"
    for r in rows:
        assert (r.group, rdflib.RDF.type, rdflib.URIRef(hto + "0000222")) in g, r.group
        assert r.value is not None and r.unit and r.locator and r.diplotype
    assert any(str(r.diplotype) == "TAS2R38 PAV/PAV" for r in rows) and any(str(r.diplotype) == "TAS2R38 AVI/AVI" for r in rows)

def test_cq22_pairs_each_mixture_rating_with_its_baseline():
    rows = _rows("cq22"); assert rows
    for r in rows:
        assert r.alone is not None and r.mixed is not None and r.condition and r.locator
    # Junge 2020: sucrose sweetness 6.32 alone, 4.53 with citric acid
    assert any(float(r.alone) == 6.32 and float(r.mixed) == 4.53 for r in rows)
    mixtures = set(kg_graph().subjects(rdflib.URIRef("https://w3id.org/tasteo/TASTEO_0000629"), None))
    assert len(rows) == len(mixtures)          # every mixture row finds exactly one baseline

def test_cq23_lists_taster_status_distributions_with_country():
    rows = _rows("cq23"); assert rows
    assert {str(r.country) for r in rows if r.country} >= {"Italy", "India", "Poland"}
    assert all(r.status and r.value is not None for r in rows)

def test_cq24_returns_sucrose_detection_thresholds_in_concentration_units_only():
    rows = _rows("cq24"); assert rows
    assert all("step score" not in str(r.unit) for r in rows)
    assert {str(r.unit) for r in rows} <= {"mM", "g/L"}
    assert len({str(r.study) for r in rows}) >= 3

def test_void_describes_the_perception_graph_as_cc_by_and_is_date_stable():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "void.ttl", format="turtle")
    void = rdflib.Namespace("http://rdfs.org/ns/void#"); dct = rdflib.Namespace("http://purl.org/dc/terms/")
    ds = rdflib.URIRef("https://w3id.org/tasteo/data/dataset/perception")
    assert {str(o) for o in g.objects(ds, dct.license)} == {"https://creativecommons.org/licenses/by/4.0/"}
    assert int(g.value(ds, void.triples)) > 1000
    sys.path.insert(0, str(ROOT / "scripts" / "kg"))
    import published_sheet as ps
    stamps = [r.checked.rsplit(":", 1)[1] for p in ps.sheet_paths() for r in ps.read_sheet(p, ps.load_compounds()) if r.checked]
    assert str(g.value(ds, dct.modified)) == max(stamps)

def test_metrics_report_perception_rows():
    text = (ROOT / "docs" / "qa" / "metrics.md").read_text()
    for needle in ("Perception KG", "studies curated", "group threshold claims", "group intensity claims",
                   "taster status distribution claims", "rows awaiting a human check", "claims checked by machine"):
        assert needle in text, needle


def test_cq21_rows_say_what_was_measured():
    rows = _rows("cq21")
    naciri = [r for r in rows if "Naciri" in str(r.studyLabel) and str(r.diplotype) == "TAS2R38 PAV/PAV"]
    assert len(naciri) == 3 and {str(r.concentration) for r in naciri} == {"0.032", "0.32", "3.2"}
    assert all(str(r.kind) == "group intensity claim" and r.stimulus and r.concentrationUnit for r in naciri)
    assert len(rows) == len({(r.result) for r in rows})
