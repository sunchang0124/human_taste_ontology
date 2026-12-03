import pathlib, subprocess, sys, csv
import rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

TasteO = "https://w3id.org/tasteo/TASTEO_"
ht = rdflib.Namespace(TasteO)
su = rdflib.Namespace("https://w3id.org/sulo/")
ex = rdflib.Namespace("https://w3id.org/tasteo/data/")

def consenting_rows():
    with open(ROOT / "data/raw/example_tasting.csv") as fh:
        return [r for r in csv.DictReader(fh)
                if (r.get("consent") or "").strip().lower() == "yes"]

def convert_example(tmp_path):
    out = tmp_path / "out.ttl"
    r = subprocess.run([sys.executable, "scripts/sheet2rdf.py",
                        "data/raw/example_tasting.csv", str(out), "--session", "test"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    g = rdflib.Graph(); g.parse(out, format="turtle")
    return g

def test_emits_one_assertion_per_rated_quality(tmp_path):
    g = convert_example(tmp_path)
    assertions = set(g.subjects(rdflib.RDF.type, rdflib.URIRef(TasteO + "0000005")))
    rows = consenting_rows()
    aftertastes = [r for r in rows
                   if (r.get("aftertaste_present") or "").strip().lower() in ("yes", "no")]
    # Four rated qualities per row (sweetness, sourness, bitterness,
    # astringency) plus one unrated aftertaste-presence assertion for each row
    # that reported one.
    assert len(assertions) == 4 * len(rows) + len(aftertastes)


def test_aftertaste_is_emitted_as_a_presence_without_an_intensity_rating(tmp_path):
    """`aftertaste_present` is a yes/no column: it must produce an
    finish-phase report that names TASTEO:0000152, with no intensity rating."""
    g = convert_example(tmp_path)
    for row in consenting_rows():
        value = row["aftertaste_present"].strip().lower()
        report = ex[f"assertion/test/{row['participant_id']}/{row['sample_id']}/aftertaste"]
        if value not in ("yes", "no"):
            assert (report, None, None) not in g
            continue
        assert (report, su.refersTo, ht["0000152"]) in g
        assert (report, su.refersTo, ht["0000213"]) in g
        presence = g.value(report, su.hasDirectPart, any=False)
        assert (presence, rdflib.RDF.type, ht["0000048"]) in g
        assert g.value(presence, su.hasValue, any=False) == rdflib.Literal(value == "yes")

def test_ratings_round_trip(tmp_path):
    g = convert_example(tmp_path)
    ratings = {rating for cls in (ht["0000006"], ht["0000007"])
               for rating in g.subjects(rdflib.RDF.type, cls)}
    values = [float(g.value(rating, su.hasValue, any=False)) for rating in ratings]
    assert values and all(0 <= v <= 100 for v in values)

def test_rows_without_consent_are_dropped(tmp_path):
    g = convert_example(tmp_path)
    ttl = g.serialize(format="turtle")
    assert "P99" not in ttl, "the no-consent participant must not appear"

def test_out_of_range_rating_is_rejected(tmp_path):
    bad = tmp_path / "bad.csv"
    src = (ROOT / "data/raw/example_tasting.csv").read_text().splitlines()
    header, first = src[0], src[1].split(",")
    cols = header.split(",")
    first[cols.index("sweetness")] = "555"
    bad.write_text("\n".join([header, ",".join(first)]))
    r = subprocess.run([sys.executable, "scripts/sheet2rdf.py", str(bad),
                        str(tmp_path / "x.ttl"), "--session", "t"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode != 0 and "555" in (r.stdout + r.stderr)


def test_missing_required_column_is_rejected(tmp_path):
    """Renaming `consent` used to be a silent consent bypass: every row failed
    the `yes` test, the converter wrote an empty graph and exited 0."""
    bad = tmp_path / "no_consent_column.csv"
    src = (ROOT / "data/raw/example_tasting.csv").read_text().splitlines()
    bad.write_text("\n".join([src[0].replace("consent", "consnt", 1)] + src[1:]))
    r = subprocess.run([sys.executable, "scripts/sheet2rdf.py", str(bad),
                        str(tmp_path / "x.ttl"), "--session", "t"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode != 0, r.stdout + r.stderr
    assert "consent" in (r.stdout + r.stderr)


def test_duplicate_participant_sample_row_is_rejected(tmp_path):
    """Two rows for the same (participant_id, sample_id) used to merge into one
    event node carrying two conflicting values for every rating."""
    dup = tmp_path / "duplicate.csv"
    src = (ROOT / "data/raw/example_tasting.csv").read_text().splitlines()
    dup.write_text("\n".join([src[0], src[1], src[1]]))
    r = subprocess.run([sys.executable, "scripts/sheet2rdf.py", str(dup),
                        str(tmp_path / "x.ttl"), "--session", "t"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode != 0, r.stdout + r.stderr
    out = r.stdout + r.stderr
    assert "P01" in out and "duplicate" in out.lower()


def test_event_report_and_experience_are_distinct(tmp_path):
    g = convert_example(tmp_path)
    for event in g.subjects(rdflib.RDF.type, ht["0000001"]):
        reporting = g.value(event, su.precedes, any=False)
        assert (reporting, rdflib.RDF.type, ht["0000042"]) in g
        session = g.value(predicate=su.hasDirectPart, object=event, any=False)
        assert (session, su.hasDirectPart, reporting) in g
        experience = g.value(event, su.hasDirectPart, any=False)
        assert (experience, rdflib.RDF.type, ht["0000040"]) in g
        reports = set(g.objects(reporting, su.hasParticipant))
        liking, = {report for report in reports if (report, rdflib.RDF.type, ht["0000043"]) in g}
        assert (liking, su.refersTo, event) in g
        assert (g.value(liking, su.hasDirectPart, any=False), rdflib.RDF.type, ht["0000007"]) in g
        assert len(reports - {liking}) >= 4
        for report in reports - {liking}:
            assert len({event, reporting, experience, report}) == 4
            assert (report, su.refersTo, experience) in g


def test_confounders_are_records_linked_to_participants(tmp_path):
    g = convert_example(tmp_path)
    for confounder_class in (ht["0000022"], ht["0000049"]):
        records = list(g.subjects(rdflib.RDF.type, confounder_class))
        assert len(records) == 1
        person, = {obj for obj in g.objects(records[0], su.refersTo)
                   if (obj, rdflib.RDF.type, su.SpatialObject) in g}
        assert person != records[0]
        assert (person, rdflib.RDF.type, confounder_class) not in g


def test_confounder_query_returns_tasters_instead_of_records(tmp_path):
    g = convert_example(tmp_path)
    g.parse(ROOT / "tasteo.owl", format="xml")
    found = {str(person).rsplit("/", 1)[-1]: str(label)
             for person, label in g.query((ROOT / "queries/cq07.rq").read_text())}
    assert found == {
        "P03": "tobacco use confounder",
        "P04": "recent smell loss confounder",
    }


def test_sulo_pro_roles_and_solid_ratings(tmp_path):
    g = convert_example(tmp_path)
    event = ex["event/test/P01/A"]
    roles = {g.value(role, rdflib.RDF.type): g.value(role, su.isFeatureOf)
             for role in g.objects(event, su.hasParticipant)}
    assert roles == {
        ht["0000002"]: ex["participant/test/P01"],
        ht["0000041"]: ex["sample/test/A"],
    }
    rating = ex["rating/test/P01/A/sweetness"]
    value = g.value(rating, su.hasValue, any=False)
    assert float(value) == 42
    assert not any(str(predicate).startswith(TasteO) for predicate in g.predicates())
