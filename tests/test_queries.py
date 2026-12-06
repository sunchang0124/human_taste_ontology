import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent

def test_validate_runs_all_competency_questions(tmp_path):
    # Converted into tmp_path, not over the committed data/rdf/example.ttl:
    # a test run must leave the working tree as it found it.
    data = tmp_path / "example.ttl"
    subprocess.run([sys.executable, "scripts/sheet2rdf.py",
                    "data/raw/example_tasting.csv", str(data),
                    "--session", "example"], cwd=ROOT, check=True)
    r = subprocess.run([sys.executable, "scripts/validate.py", "--data", str(data)],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.count("PASS") >= 20, r.stdout

def test_every_cq_file_is_valid_sparql():
    import rdflib.plugins.sparql as sp
    for q in sorted((ROOT / "queries").glob("*.rq")):
        sp.prepareQuery(q.read_text())

def test_profile_questions_run_against_the_profile_graph(tmp_path):
    """cq09-cq14 are only meaningful with the profile graph loaded; running them
    against the tasting data alone would pass vacuously if they were written
    loosely."""
    profiles = tmp_path / "profiles.ttl"
    subprocess.run([sys.executable, "scripts/profile2rdf.py",
                    "data/raw/example_profiles.csv", str(profiles),
                    "--tastants", "data/raw/example_food_tastants.csv",
                    "--gap-report", str(tmp_path / "gaps.md")], cwd=ROOT, check=True)
    r = subprocess.run([sys.executable, "scripts/validate.py", "--profiles", str(profiles)],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    for cq in ("cq09", "cq10", "cq11", "cq12", "cq13", "cq14"):
        assert f"PASS  {cq}" in r.stdout.replace("  ", "  "), f"{cq} returned no rows\n{r.stdout}"

def test_chain_questions_return_rows(tmp_path):
    r = subprocess.run([sys.executable, "scripts/validate.py"], cwd=ROOT, capture_output=True, text=True)
    for cq in ("cq15", "cq16"):
        assert f"PASS  {cq}" in r.stdout, r.stdout


def test_cq16_walks_group_to_diplotype_to_haplotype():
    import rdflib
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml")
    g.parse(ROOT / "data" / "rdf" / "profiles.ttl", format="turtle")
    rows = list(g.query((ROOT / "queries" / "cq16.rq").read_text()))
    assert rows
    labels = {str(v) for row in rows for v in row if v is not None}
    assert {"PAV", "AVI"} <= labels, f"haplotype labels missing from cq16 rows: {labels}"


def test_cq02_does_not_count_a_rating_twice_when_a_status_datum_is_duplicated():
    """A second, identical PROP status datum for one taster and session conforms to
    the shapes; it must not change the group means or the number of ratings."""
    import rdflib
    sulo = rdflib.Namespace("https://w3id.org/sulo/")
    status = rdflib.URIRef("https://w3id.org/tasteo/TASTEO_0000045")
    query = (ROOT / "queries" / "cq02.rq").read_text()

    def rows(graph):
        return sorted((str(r[0]), float(r[1]), int(r[2])) for r in graph.query(query))

    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml")
    g.parse(ROOT / "data" / "rdf" / "example.ttl", format="turtle")
    before = rows(g)
    assert before
    for datum in sorted(g.subjects(rdflib.RDF.type, status)):
        copy = rdflib.URIRef(str(datum) + "-copy")
        for predicate, obj in list(g.predicate_objects(datum)):
            g.add((copy, predicate, obj))
    assert rows(g) == before
