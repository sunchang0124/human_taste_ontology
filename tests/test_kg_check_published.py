"""The source checker: a row is stamped only when its printed cell occurs in
the fetched full text. No network here: the text is passed in."""
import csv, io, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "kg"))
import check_published as cp  # noqa: E402
import published_sheet as ps  # noqa: E402

BASE = dict(group_label="PAV/PAV", group_kind="diplotype", n="18", result_type="threshold",
            threshold_kind="detection", quality="bitterness", compound="6-propyl-2-thiouracil",
            concentration="", concentration_unit="", stimulus_form="aqueous solution", agent="",
            agent_condition="", rule="", taster_status="", method="staircase", statistic="mean",
            value="0.579", dispersion="0.10", dispersion_type="SD", unit="mM", locator="Table 2",
            printed="0.579 ± 0.10", checked="", note="")
TODAY = "2026-11-12"


def sheet(tmp_path, *rows, name="pmid15547448.csv"):
    buf = io.StringIO(); buf.write("# values as printed, do not edit by hand\n")
    w = csv.DictWriter(buf, fieldnames=ps.COLUMNS, lineterminator="\n"); w.writeheader()
    for r in rows:
        w.writerow({**BASE, **r})
    p = tmp_path / name; p.write_text(buf.getvalue()); return p


def checked(path):
    return [r["checked"] for r in csv.DictReader(l for l in path.read_text().splitlines() if not l.startswith("#"))]


def test_printed_cell_found_is_stamped_in_place(tmp_path):
    p = sheet(tmp_path, {}, {"group_label": "AVI/AVI", "value": "9.9", "dispersion": "9.9", "printed": "9.9 ± 9.9"})
    before = p.read_text().splitlines()
    stamped, failures = cp.check_sheet(p, "Table 2 PAV/PAV 0.579 ± 0.10 mM", TODAY)
    after = p.read_text().splitlines()
    assert stamped == 1 and len(failures) == 1
    assert checked(p) == ["machine:2026-11-12", ""]
    assert after[0] == before[0] and after[1] == before[1] and after[3] == before[3]
    assert after[2] != before[2] and len(after) == len(before)
    assert p.read_text().endswith("\n")
    assert ps.read_sheet(p, ps.load_compounds())[0].checked == "machine:2026-11-12"


def test_printed_cell_not_in_source_is_not_stamped(tmp_path):
    p = sheet(tmp_path, {}); before = p.read_bytes()
    stamped, failures = cp.check_sheet(p, "PAV/PAV 0.597 ± 0.10 mM", TODAY)
    assert stamped == 0
    assert failures == ["pmid15547448.csv:3: printed cell '0.579 ± 0.10' not found in the source text"]
    assert p.read_bytes() == before


def test_whitespace_and_minus_variants_match(tmp_path):
    p = sheet(tmp_path, {}, {"group_label": "AVI/AVI", "value": "-0.3", "printed": "-0.3", "dispersion": "", "dispersion_type": ""})
    stamped, failures = cp.check_sheet(p, "x 0.579 ± 0.10 y −0.3 z", TODAY)
    assert (stamped, failures) == (2, [])


def test_a_number_inside_a_longer_number_does_not_match(tmp_path):
    p = sheet(tmp_path, {"value": "57", "printed": "57", "dispersion": "", "dispersion_type": ""})
    stamped, failures = cp.check_sheet(p, "the mean was 0.579 and n = 157 and 57.3", TODAY)
    assert stamped == 0 and len(failures) == 1
    stamped, _ = cp.check_sheet(p, "a count of 57. Then", TODAY)
    assert stamped == 1


def test_existing_stamp_is_not_overwritten(tmp_path):
    p = sheet(tmp_path, {"checked": "human:CS:2026-11-01"}); before = p.read_bytes()
    assert cp.check_sheet(p, "0.579 ± 0.10", TODAY) == (0, [])
    assert p.read_bytes() == before


def test_human_rows_are_left_alone(tmp_path):
    p = sheet(tmp_path, {}); before = p.read_bytes()
    studies = {"15547448": {"pmid": "15547448", "pmcid": "PMC1397913", "access": "pmc-html"}}

    def no_fetch(pmcid):
        raise AssertionError("a pmc-html study must not be fetched")
    stamped, failures, awaiting = cp.check_all([p], studies, TODAY, fetch=no_fetch)
    assert (stamped, failures, awaiting) == (0, [], {"pmid15547448.csv": 1})
    assert p.read_bytes() == before


def test_bioc_study_is_fetched_and_stamped(tmp_path):
    p = sheet(tmp_path, {})
    studies = {"15547448": {"pmid": "15547448", "pmcid": "PMC1397913", "access": "bioc"}}
    stamped, failures, awaiting = cp.check_all([p], studies, TODAY, fetch=lambda pmcid: "0.579 ± 0.10")
    assert (stamped, failures, awaiting) == (1, [], {})


def test_sheet_without_a_study_row_is_a_failure(tmp_path):
    p = sheet(tmp_path, {})
    stamped, failures, _ = cp.check_all([p], {}, TODAY, fetch=lambda pmcid: "")
    assert stamped == 0 and failures == ["pmid15547448.csv: no row in studies.tsv for PMID 15547448"]


# --- final-review fixes ---
def test_printed_cell_occurring_twice_is_not_stamped(tmp_path):
    p = sheet(tmp_path, {})
    stamped, failures = cp.check_sheet(p, "A 0.579 ± 0.10 and B 0.579 ± 0.10", TODAY)
    assert stamped == 0 and failures == ["pmid15547448.csv:3: printed cell '0.579 ± 0.10' occurs 2 times in the source text; "
                                         "add the row label so that it is found once"]


def test_lost_sign_and_superscript_do_not_match(tmp_path):
    assert not cp.occurs("0.3", "a value of \u22120.3 here") and not cp.occurs("0.3", "a value of -0.3 here")
    assert cp.occurs("-0.3", "a value of \u22120.3 here")
    assert not cp.occurs("102", "about 10\u00b2 cells") and not cp.occurs("0.5791", "0.579\u00b9 was")


def test_machine_stamped_row_is_rechecked_and_reported_when_the_cell_is_gone(tmp_path):
    p = sheet(tmp_path, {"checked": "machine:2026-11-01"}); before = p.read_bytes()
    stamped, failures = cp.check_sheet(p, "nothing relevant", TODAY)
    assert stamped == 0 and p.read_bytes() == before
    assert failures == ["pmid15547448.csv:3: stamped machine:2026-11-01 but printed cell '0.579 ± 0.10' not found in the source text"]
    assert cp.check_sheet(p, "0.579 ± 0.10", TODAY) == (0, [])


def test_crlf_sheet_keeps_its_line_endings_and_quoting(tmp_path):
    p = sheet(tmp_path, {"note": "a, quoted note"}, {"group_label": "AVI/AVI", "value": "9.9", "printed": "9.9 ± 9.9", "dispersion": "9.9"})
    p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n")); before = p.read_bytes().split(b"\r\n")
    assert cp.check_sheet(p, "0.579 ± 0.10", TODAY)[0] == 1
    after = p.read_bytes().split(b"\r\n")
    assert len(after) == len(before) and b"\n" not in b"".join(after)
    assert [a == b for a, b in zip(after, before)] == [True, True, False, True, True]
    assert after[2] == before[2].replace(b",,\"a, quoted note\"", b",machine:2026-11-12,\"a, quoted note\"")
