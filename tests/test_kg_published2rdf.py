"""Stamped sheet rows become group result claims; everything else is listed
in the gap report and stays out of the graph."""
import csv, io, pathlib, sys
from decimal import Decimal
import pytest, rdflib
from rdflib import Literal, RDF, RDFS, URIRef
from rdflib.namespace import XSD
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "kg"))
import published2rdf as p2r  # noqa: E402
import published_sheet as ps  # noqa: E402

TasteO = "https://w3id.org/tasteo/TASTEO_"; OBO = "http://purl.obolibrary.org/obo/"
EX = "https://w3id.org/tasteo/data/"
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#"); DCT = rdflib.Namespace("http://purl.org/dc/terms/")
def T(l): return URIRef(TasteO + l)
STUDY = EX + "study/pmid15547448"
PUBMED = URIRef("https://identifiers.org/pubmed:15547448")

BASE = dict(group_label="PAV/PAV", group_kind="diplotype", n="18", result_type="threshold",
            threshold_kind="detection", quality="bitterness", compound="6-propyl-2-thiouracil",
            concentration="", concentration_unit="", stimulus_form="aqueous solution", agent="",
            agent_condition="", rule="", taster_status="", method="staircase", statistic="mean",
            value="0.579", dispersion="0.10", dispersion_type="SD", unit="mM", locator="Table 2",
            printed="0.579 ± 0.10", checked="machine:2026-11-12", note="as printed")
MIX = dict(result_type="intensity", threshold_kind="", quality="sourness", compound="citric acid",
           concentration="5", concentration_unit="mM", agent="sucrose", agent_condition="10% w/v",
           rule="TASTEO:0000415", group_label="adults", group_kind="population", unit="9-point category scale",
           dispersion="", dispersion_type="", value="4.2", printed="4.2")
DIST = dict(result_type="status distribution", threshold_kind="", quality="", compound="", taster_status="PROP non-taster",
            group_label="all participants", group_kind="population", n="60", statistic="count", value="17",
            dispersion="", dispersion_type="", unit="participants", printed="17")
STUDIES = ("pmid\tpmcid\tdoi\tfirst_author\tyear\tjournal\tcountry\tpopulation\tn_total\taccess\tstatus\tnote\n"
           "15547448\tPMC1397913\t10.1/x\tDuffy VB\t2004\tAlcohol Clin Exp Res\tUSA\thealthy adults\t84\tbioc\tcurated\t\n"
           "37242298\tPMC10222862\t10.2/y\tAoki K\t2023\tNutrients\t\t\t\tbioc\tfigure-only\tValues in figures only.\n")


def res(tmp_path, i):
    """IRI of the claim made from the i-th data row of the fixture sheet."""
    rows = ps.read_sheet(tmp_path / "published" / "pmid15547448.csv", ps.load_compounds())
    return URIRef(STUDY + "/result/" + rows[i].key)


def setup(tmp_path, *rows):
    raw = tmp_path / "published"; raw.mkdir(exist_ok=True)
    (raw / "studies.tsv").write_text(STUDIES)
    buf = io.StringIO(); buf.write("# comment\n")
    w = csv.DictWriter(buf, fieldnames=ps.COLUMNS, lineterminator="\n"); w.writeheader()
    for r in rows:
        w.writerow({**BASE, **r})
    (raw / "pmid15547448.csv").write_text(buf.getvalue())
    return raw, tmp_path / "perception.ttl", tmp_path / "gaps.md"


def run(tmp_path, *rows):
    raw, out, gaps = setup(tmp_path, *rows)
    counts = p2r.convert(raw, out, gaps)
    g = rdflib.Graph(); g.parse(out, format="turtle")
    return g, counts, gaps.read_text()


def test_threshold_row_becomes_a_group_threshold_claim(tmp_path):
    g, counts, _ = run(tmp_path, {})
    assert counts == (1, 0)
    c = res(tmp_path, 0); grp = URIRef(STUDY + "/group/pav-pav"); s = URIRef(STUDY)
    expect = [
        (c, RDF.type, T("0000437")), (c, T("0000614"), grp), (c, T("0000615"), s),
        (c, T("0000616"), Literal(Decimal("0.579"))), (c, T("0000617"), Literal("mean")),
        (c, T("0000618"), Literal(Decimal("0.10"))), (c, T("0000619"), Literal("SD")),
        (c, T("0000620"), Literal("mM")), (c, T("0000622"), Literal("Table 2")),
        (c, T("0000601"), URIRef(OBO + "CHEBI_8502")), (c, T("0000602"), T("0000114")),
        (c, T("0000623"), Literal("aqueous solution")), (c, T("0000624"), Literal("staircase")),
        (c, T("0000628"), Literal("detection")), (c, RDFS.comment, Literal("as printed")),
        (c, T("0000094"), T("0000241")), (c, T("0000093"), Literal("PMID:15547448")),
        (c, PROV.wasDerivedFrom, PUBMED), (c, DCT.source, PUBMED),
        (s, RDF.type, T("0000441")), (s, RDFS.label, Literal("Duffy VB 2004, Alcohol Clin Exp Res")),
        (s, DCT.source, PUBMED), (s, PROV.wasDerivedFrom, PUBMED),
        (s, RDFS.comment, Literal("healthy adults")), (s, DCT.spatial, Literal("USA")),
        (grp, RDF.type, T("0000222")), (grp, RDFS.label, Literal("PAV/PAV")),
        (grp, T("0000621"), Literal(18)), (grp, T("0000065"), T("0000037")),
    ]
    for t in expect:
        assert t in g, t
    assert g.value(c, T("0000616")).datatype == XSD.decimal
    assert not list(g.objects(c, T("0000606"))) and not list(g.objects(c, T("0000625")))


def test_concentration_is_written_with_its_unit(tmp_path):
    g, _, _ = run(tmp_path, {"concentration": "0.32", "concentration_unit": "mM"},
                  {"group_label": "AVI/AVI", "concentration": "320", "concentration_unit": "µM"})
    assert (res(tmp_path, 0), T("0000606"), Literal(Decimal("0.32"))) in g
    assert (res(tmp_path, 0), T("0000607"), URIRef(OBO + "UO_0000063")) in g
    assert (res(tmp_path, 1), T("0000607"), URIRef(OBO + "UO_0000064")) in g


def test_pooled_and_rare_diplotypes_get_local_individuals(tmp_path):
    labels = ["PAV/AVI or AVI/AVI", "AAI/AVI", "AV/PA", "PAV/PAV", "TAS2R38 PAV/AVI", "AVI/AVI"]
    g, _, _ = run(tmp_path, *[{"group_label": l, "n": ""} for l in labels])
    named = {T("0000037"), T("0000038"), T("0000039")}
    for label in labels[:3]:
        (grp,) = g.subjects(RDFS.label, Literal(label), unique=True) if False else \
            [s for s in g.subjects(RDFS.label, Literal(label)) if "/group/" in str(s)]
        (d,) = g.objects(grp, T("0000065"))
        assert d not in named and str(d).startswith(STUDY + "/diplotype/"), label
        assert (d, RDF.type, T("0000015")) in g and (d, RDFS.label, Literal(label)) in g
    for label, local in (("PAV/PAV", "0000037"), ("TAS2R38 PAV/AVI", "0000038"), ("AVI/AVI", "0000039")):
        (grp,) = [s for s in g.subjects(RDFS.label, Literal(label)) if "/group/" in str(s)]
        assert set(g.objects(grp, T("0000065"))) == {T(local)}, label


def test_unstamped_row_is_excluded_and_listed(tmp_path):
    g, counts, gaps = run(tmp_path, {}, {"group_label": "AVI/AVI", "checked": "", "locator": "Table 3"})
    assert counts == (1, 1)
    assert len(set(g.subjects(RDF.type, T("0000437")))) == 1
    assert not list(g.subjects(RDFS.label, Literal("AVI/AVI")))
    assert "pmid15547448.csv:4" in gaps and "Table 3" in gaps
    assert "37242298" in gaps and "Values in figures only." in gaps


def test_conflicting_group_sizes_are_an_error(tmp_path):
    raw, out, gaps = setup(tmp_path, {"n": "18"}, {"n": "20", "threshold_kind": "recognition"})
    with pytest.raises(ps.SheetError) as e:
        p2r.convert(raw, out, gaps)
    assert "pmid15547448.csv:4: group 'PAV/PAV' has n 20 but line 3 says 18" in str(e.value)
    g, _, _ = run(tmp_path, {"n": "18"}, {"n": "", "threshold_kind": "recognition"})
    groups = [s for s in g.subjects(RDFS.label, Literal("PAV/PAV"))]
    assert len(groups) == 1 and set(g.objects(groups[0], T("0000621"))) == {Literal(18)}


def test_mixture_row_carries_agent_condition_and_rule(tmp_path):
    g, _, _ = run(tmp_path, MIX)
    c = res(tmp_path, 0)
    assert (c, RDF.type, T("0000438")) in g
    assert (c, T("0000625"), URIRef(OBO + "CHEBI_17992")) in g
    assert (c, T("0000626"), Literal("10% w/v")) in g
    assert (c, T("0000629"), T("0000415")) in g
    assert (URIRef(STUDY + "/group/adults"), RDF.type, T("0000220")) in g


def test_rule_target_must_match_the_row_quality(tmp_path):
    raw, out, gaps = setup(tmp_path, {**MIX, "quality": "sweetness", "compound": "sucrose", "agent": "citric acid"})
    with pytest.raises(ps.SheetError) as e:
        p2r.convert(raw, out, gaps)
    assert "pmid15547448.csv:3: rule TASTEO:0000415 targets sourness, but the row rates sweetness" in str(e.value)
    assert "unknown rule" in _error(tmp_path, {**MIX, "rule": "TASTEO:0000499"})
    # a rule about a kind of bitterness accepts a row that rates bitterness
    g, _, _ = run(tmp_path, {**MIX, "quality": "bitterness", "compound": "caffeine", "rule": "TASTEO:0000412"})
    assert (res(tmp_path, 0), T("0000629"), T("0000412")) in g


def _error(tmp_path, *rows):
    raw, out, gaps = setup(tmp_path, *rows)
    with pytest.raises(ps.SheetError) as e:
        p2r.convert(raw, out, gaps)
    return str(e.value)


def test_distribution_row_carries_status_and_count(tmp_path):
    g, _, _ = run(tmp_path, DIST, {**DIST, "taster_status": "PROP taster", "value": "43", "printed": "43"})
    c = res(tmp_path, 0)
    assert (c, RDF.type, T("0000439")) in g and (c, T("0000627"), T("0000012")) in g
    # Turtle writes a whole xsd:decimal as 17.0; the value is what must survive
    assert g.value(c, T("0000616")).toPython() == Decimal("17") and (c, T("0000617"), Literal("count")) in g
    assert (URIRef(STUDY + "/group/all-participants"), T("0000621"), Literal(60)) in g
    c2 = res(tmp_path, 1)
    assert (c2, T("0000627"), T("0000011")) in g and (c2, RDFS.label, Literal("PROP taster")) in g


def test_converter_writes_no_graph_when_any_sheet_is_malformed(tmp_path):
    raw, out, gaps = setup(tmp_path, {}, {"statistic": "average"})
    out.write_text("# previous build\n")
    with pytest.raises(ps.SheetError):
        p2r.convert(raw, out, gaps)
    assert out.read_text() == "# previous build\n" and not gaps.exists()


def test_sheet_without_a_registry_row_is_an_error(tmp_path):
    raw, out, gaps = setup(tmp_path, {})
    (raw / "pmid999.csv").write_text((raw / "pmid15547448.csv").read_text())
    with pytest.raises(ps.SheetError) as e:
        p2r.convert(raw, out, gaps)
    assert "pmid999.csv: no row in studies.tsv" in str(e.value)


def test_output_is_byte_stable(tmp_path):
    raw, out, gaps = setup(tmp_path, {}, MIX, DIST)
    p2r.convert(raw, out, gaps); a = (out.read_bytes(), gaps.read_bytes())
    p2r.convert(raw, out, gaps)
    assert (out.read_bytes(), gaps.read_bytes()) == a


def test_reversed_haplotype_order_names_the_same_diplotype(tmp_path):
    """AVI/PAV is PAV/AVI: the order in which a paper prints the two haplotypes carries no meaning."""
    g, _, _ = run(tmp_path, {"group_label": "AVI/PAV", "n": ""})
    (grp,) = [s for s in g.subjects(RDFS.label, Literal("AVI/PAV")) if "/group/" in str(s)]
    assert set(g.objects(grp, T("0000065"))) == {T("0000038")}


def test_shipped_perception_graph_conforms():
    import subprocess
    r = subprocess.run([sys.executable, "scripts/shacl_check.py", "kg/perception.ttl"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    sys.path.insert(0, str(ROOT / "scripts"))
    import shacl_check
    assert ROOT / "kg" / "perception.ttl" in shacl_check.default_graphs()


def test_every_shipped_claim_comes_from_a_stamped_row():
    compounds = ps.load_compounds()
    stamped = sum(1 for p in ps.sheet_paths() for r in ps.read_sheet(p, compounds) if r.checked)
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "perception.ttl", format="turtle")
    claims = {s for c in ("0000437", "0000438", "0000439") for s in g.subjects(RDF.type, T(c))}
    assert stamped > 0 and len(claims) == stamped


# --- final-review fixes ---
def test_claim_iri_does_not_change_when_rows_move(tmp_path):
    g1, _, _ = run(tmp_path, {})
    (c1,) = g1.subjects(RDF.type, T("0000437"))
    g2, _, _ = run(tmp_path, {"group_label": "AVI/AVI", "n": ""}, {})
    assert c1 in set(g2.subjects(RDF.type, T("0000437"))) and "/result/3" not in str(c1)


def test_group_size_from_an_unstamped_row_stays_out(tmp_path):
    g, _, _ = run(tmp_path, {"n": ""}, {"n": "99", "threshold_kind": "recognition", "checked": ""})
    assert not list(g.objects(URIRef(STUDY + "/group/pav-pav"), T("0000621")))


def test_one_group_label_with_two_kinds_is_an_error(tmp_path):
    msg = _error(tmp_path, {}, {"group_kind": "population", "threshold_kind": "recognition"})
    assert "pmid15547448.csv:4: group 'PAV/PAV' is 'population' here but 'diplotype' on line 3" in msg


def test_machine_stamp_on_a_paper_the_checker_cannot_fetch_is_an_error(tmp_path):
    raw, out, gaps = setup(tmp_path, {})
    (raw / "studies.tsv").write_text(STUDIES.replace("\tbioc\tcurated", "\tpmc-html\tcurated"))
    with pytest.raises(ps.SheetError) as e:
        p2r.convert(raw, out, gaps)
    assert "pmid15547448.csv:3: machine stamp on a study whose access is 'pmc-html'" in str(e.value)
    (raw / "pmid15547448.csv").write_text((raw / "pmid15547448.csv").read_text().replace("machine:2026-11-12", "human:CS:2026-11-12"))
    assert p2r.convert(raw, out, gaps) == (1, 0)


def test_gap_report_repeats_the_study_note_for_rows_awaiting_a_check(tmp_path):
    raw, out, gaps = setup(tmp_path, {"checked": ""})
    (raw / "studies.tsv").write_text(STUDIES.replace("\tbioc\tcurated\t\n", "\tpublisher\tcurated\tSecond-hand transcription; compare every row.\n"))
    p2r.convert(raw, out, gaps)
    assert "Second-hand transcription; compare every row." in gaps.read_text()


def test_study_node_is_a_published_study_report_not_a_tasting_session(tmp_path):
    g, _, _ = run(tmp_path, {})
    assert set(g.objects(URIRef(STUDY), RDF.type)) == {T("0000441")}


def test_hwang_dispersion_is_not_called_a_standard_error():
    """The paper calls its ± an SEM, but ±1.10 on a 0-6 score with n = 190 cannot be one."""
    rows = ps.read_sheet(ps.RAW / "pmid29436203.csv", ps.load_compounds())
    assert len(rows) == 30 and {r.dispersion_type for r in rows} == {"unstated"}
    assert all("impossible" in r.note for r in rows)
