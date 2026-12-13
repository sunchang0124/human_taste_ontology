"""The two graphs of individual tasting records converted from open datasets.
The source files are not committed, so these tests read the committed graphs
and exercise the converter on small made-up input."""
import csv, pathlib, sys
import pytest, rdflib
from rdflib import RDF

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "tasting"))
import published_tastings as pt  # noqa: E402

T = rdflib.Namespace("https://w3id.org/tasteo/TASTEO_")
SULO = rdflib.Namespace("https://w3id.org/sulo/")


def graph(name):
    g = rdflib.Graph(); g.parse(ROOT / "kg" / name, format="turtle"); return g


def count(g, local):
    return len(set(g.subjects(RDF.type, T[local])))


def test_sources_file_names_doi_licence_and_hash_for_both_datasets():
    rows = {r["key"]: r for r in csv.DictReader(open(ROOT / "data" / "raw" / "tasting" / "SOURCES.tsv"), delimiter="\t")}
    assert set(rows) == {"yeomans2022", "mennella2014"}
    assert rows["yeomans2022"]["licence"] == "CC BY 4.0" and rows["mennella2014"]["licence"] == "CC0 1.0"
    assert all(len(r["sha256"]) == 64 and r["dataset_doi"].startswith("10.") for r in rows.values())


def test_source_files_are_not_committed():
    assert not list((ROOT / "data" / "raw" / "tasting").glob("*.csv")) and not list((ROOT / "data" / "raw" / "tasting").glob("*.xlsx"))


def test_yeomans_graph_has_one_event_per_person_and_solution():
    g = graph("tasting-yeomans2022.ttl")
    assert count(g, "0000017") == 236 and count(g, "0000045") == 236
    assert count(g, "0000001") == count(g, "0000006") == count(g, "0000005") == 236 * 6
    assert count(g, "0000003") == 6 and count(g, "0000067") == 6
    values = [float(o) for s in g.subjects(RDF.type, T["0000006"]) for o in g.objects(s, SULO.hasValue)]
    assert len(values) == 1416 and min(values) >= 0 and max(values) <= 100


def test_yeomans_graph_carries_no_personal_covariates():
    text = (ROOT / "kg" / "tasting-yeomans2022.ttl").read_text().lower()
    for word in ("bmi", "tfeq", "hunger", "female", "male"):
        assert word not in text


def test_mennella_graph_has_thresholds_and_position_49_genotypes():
    g = graph("tasting-mennella2014.ttl")
    assert count(g, "0000009") == 227 and count(g, "0000069") == 35 and count(g, "0000068") == 267
    assert {str(o) for s in g.subjects(RDF.type, T["0000068"]) for o in g.objects(s, SULO.hasValue)} == {"A:A", "A:P", "P:P"}
    assert {float(o) for s in g.subjects(RDF.type, T["0000009"]) for o in g.objects(s, SULO.hasValue)} == {56.0, 180.0, 560.0}
    assert {float(o) for s in g.subjects(RDF.type, T["0000069"]) for o in g.objects(s, SULO.hasValue)} == {560.0}
    people = set(g.subjects(RDF.type, SULO.SpatialObject)) - set(g.subjects(RDF.type, T["0000003"]))
    assert len(people) == 271


def test_both_graphs_name_their_source_and_licence():
    dct = rdflib.Namespace("http://purl.org/dc/terms/")
    for name, doi, lic in (("tasting-yeomans2022.ttl", "10.25377/sussex.14822634.v1", "licenses/by/4.0/"),
                           ("tasting-mennella2014.ttl", "10.5061/dryad.1jb04", "publicdomain/zero/1.0/")):
        g = graph(name)
        assert rdflib.URIRef(f"https://doi.org/{doi}") in set(g.objects(None, dct.source))
        assert any(lic in str(o) for o in g.objects(None, dct.license))


def test_converter_refuses_a_file_with_another_hash(tmp_path, monkeypatch):
    monkeypatch.setattr(pt, "RAW", tmp_path)
    (tmp_path / "yeomans2022.csv").write_text("not the dataset\n")
    with pytest.raises(pt.SourceError, match="SHA-256"):
        pt.checked_path("yeomans2022")
    (tmp_path / "yeomans2022.csv").unlink()
    with pytest.raises(pt.SourceError, match="missing"):
        pt.checked_path("yeomans2022")


def _yeomans_row(pid, status="MT", rating="10"):
    row = {"Participant ID": pid, "PROP_gLMS": status}
    row.update({c: rating for c in pt.YEOMANS_STIMULI})
    return row


def _write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def test_converter_rejects_out_of_range_rating_unknown_status_and_repeated_id(tmp_path):
    p = tmp_path / "x.csv"
    _write(p, [_yeomans_row("1", rating="101")])
    with pytest.raises(pt.SourceError, match="outside"):
        pt.yeomans(p)
    _write(p, [_yeomans_row("1", status="??")])
    with pytest.raises(pt.SourceError, match="status"):
        pt.yeomans(p)
    _write(p, [_yeomans_row("1"), _yeomans_row("1")])
    with pytest.raises(pt.SourceError, match="repeated"):
        pt.yeomans(p)
    _write(p, [_yeomans_row("1"), _yeomans_row("2", status="ST")])
    assert len(set(pt.yeomans(p).subjects(RDF.type, T["0000001"]))) == 12
