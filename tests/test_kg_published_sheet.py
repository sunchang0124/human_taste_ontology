"""The curation sheet format of the Perception-evidence KG: one row per printed
number, validated as a whole before anything is converted."""
import pathlib, re, sys
from decimal import Decimal
import pytest
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "kg"))
import published_sheet as ps  # noqa: E402

COMPOUNDS = {"6-propyl-2-thiouracil": "CHEBI:8502", "sucrose": "CHEBI:17992", "citric acid": "CHEBI:30769"}
BASE = dict(group_label="PAV/PAV", group_kind="diplotype", n="18", result_type="threshold",
            threshold_kind="detection", quality="bitterness", compound="6-propyl-2-thiouracil",
            concentration="", concentration_unit="", stimulus_form="aqueous solution", agent="",
            agent_condition="", rule="", taster_status="", method="staircase", statistic="mean",
            value="0.579", dispersion="0.10", dispersion_type="SD", unit="mM", locator="Table 2",
            printed="0.579 ± 0.10", checked="", note="")


def sheet(tmp_path, *rows, name="pmid15547448.csv", comment=True):
    import csv, io
    buf = io.StringIO()
    if comment:
        buf.write("# a comment line\n")
    w = csv.DictWriter(buf, fieldnames=ps.COLUMNS, lineterminator="\n"); w.writeheader()
    for r in rows:
        w.writerow({**BASE, **r})
    p = tmp_path / name; p.write_text(buf.getvalue()); return p


def errors(tmp_path, *rows):
    with pytest.raises(ps.SheetError) as e:
        ps.read_sheet(sheet(tmp_path, *rows), COMPOUNDS)
    return str(e.value)


def test_valid_row_parses_to_typed_fields(tmp_path):
    (row,) = ps.read_sheet(sheet(tmp_path, {}), COMPOUNDS)
    assert row.value == Decimal("0.579") and row.dispersion == Decimal("0.10")
    assert row.n == 18 and row.pmid == "15547448" and row.line == 3
    assert row.concentration is None and row.quality == "0000114"
    assert row.compound == "6-propyl-2-thiouracil" and row.printed == "0.579 ± 0.10"


def test_dispersion_needs_a_type_and_value_needs_a_unit(tmp_path):
    msg = errors(tmp_path, {"dispersion_type": ""}, {"unit": ""})
    assert "pmid15547448.csv:3: dispersion without dispersion_type" in msg
    assert "pmid15547448.csv:4: value without unit" in msg


def test_unknown_statistic_compound_and_quality_are_errors(tmp_path):
    msg = errors(tmp_path, {"statistic": "average"}, {"compound": "PROP"}, {"quality": "bitter-ish"})
    assert ":3: unknown statistic 'average'" in msg
    assert ":4: unknown compound 'PROP'" in msg
    assert ":5: unknown quality 'bitter-ish'" in msg


def test_threshold_needs_a_kind_and_distribution_needs_a_status(tmp_path):
    msg = errors(tmp_path, {"threshold_kind": ""},
                 {"result_type": "status distribution", "threshold_kind": "", "taster_status": "",
                  "statistic": "count", "unit": "tasters", "dispersion": "", "dispersion_type": ""},
                 {"result_type": "intensity", "threshold_kind": "detection"})
    assert ":3: threshold row needs threshold_kind" in msg
    assert ":4: status distribution row needs taster_status" in msg
    assert ":5: threshold_kind is only for threshold rows" in msg


def test_rule_without_agent_is_an_error(tmp_path):
    msg = errors(tmp_path, {"result_type": "intensity", "threshold_kind": "", "rule": "TASTEO:0000411"})
    assert ":3: rule without agent" in msg


def test_concentration_needs_a_known_unit(tmp_path):
    msg = errors(tmp_path, {"concentration": "0.32"}, {"concentration": "0.32", "concentration_unit": "g/L"})
    assert ":3: concentration without concentration_unit" in msg
    assert ":4: unknown concentration_unit 'g/L'" in msg
    (row,) = ps.read_sheet(sheet(tmp_path, {"concentration": "0.32", "concentration_unit": "mM"}), COMPOUNDS)
    assert row.concentration == Decimal("0.32")


def test_checked_stamp_format(tmp_path):
    for ok in ("machine:2026-11-12", "human:CS:2026-11-12", ""):
        assert ps.read_sheet(sheet(tmp_path, {"checked": ok}), COMPOUNDS)[0].checked == ok
    assert ":3: bad checked stamp 'yes'" in errors(tmp_path, {"checked": "yes"})


def test_value_must_be_a_number_and_printed_and_locator_are_required(tmp_path):
    msg = errors(tmp_path, {"value": "0.5-0.7"}, {"printed": ""}, {"locator": ""}, {"n": "about 20"})
    assert ":3: value '0.5-0.7' is not a number" in msg
    assert ":4: printed is empty" in msg and ":5: locator is empty" in msg
    assert ":6: n 'about 20' is not a whole number" in msg


def test_unexpected_columns_are_an_error(tmp_path):
    p = tmp_path / "pmid1.csv"; p.write_text("group_label,value\nx,1\n")
    with pytest.raises(ps.SheetError) as e:
        ps.read_sheet(p, COMPOUNDS)
    assert "pmid1.csv:1: columns differ from the sheet format" in str(e.value)


def test_shipped_registry_and_map_are_well_formed():
    studies = ps.load_studies()
    assert len(studies) >= 28
    for pmid, s in studies.items():
        assert pmid.isdigit(), pmid
        assert s["access"] in ps.ACCESS and s["status"] in ps.STATUS, pmid
        assert s["first_author"] and s["year"].isdigit() and s["journal"], pmid
    for name, curie in ps.load_compounds().items():
        assert re.fullmatch(r"CHEBI:\d+", curie), name
    have = {p.stem.removeprefix("pmid") for p in ps.sheet_paths()}
    curated = {p for p, s in studies.items() if s["status"] == "curated"}
    assert curated == have
    compounds = ps.load_compounds()
    for p in ps.sheet_paths():
        ps.read_sheet(p, compounds)


# --- final-review fixes ---
def test_value_and_dispersion_must_be_numbers_of_the_printed_cell(tmp_path):
    """A digit mistyped in `value` must fail even when `printed` is right."""
    msg = errors(tmp_path, {"value": "0.597"}, {"dispersion": "0.01", "group_label": "PAV/AVI"}, {"value": "0.57", "group_label": "AVI/AVI"})
    assert ":3: value 0.597 is not a number in the printed cell '0.579 ± 0.10'" in msg
    assert ":4: dispersion 0.01 is not a number in the printed cell '0.579 ± 0.10'" in msg
    assert ":5: value 0.57 is not a number in the printed cell" in msg       # a fragment of 0.579 is not it
    ok = ps.read_sheet(sheet(tmp_path, {"value": "26", "dispersion": "", "dispersion_type": "", "printed": "AVI/AVI 172 18 26 31 47 68"},
                             {"value": "6.32", "dispersion": "", "dispersion_type": "", "printed": "Sweetness 1.53a 6.32d 4.53c", "group_label": "b"},
                             {"value": "-0.3", "dispersion": "", "dispersion_type": "", "printed": "\u22120.3", "group_label": "c"}), COMPOUNDS)
    assert len(ok) == 3


def test_line_numbers_survive_blank_lines(tmp_path):
    p = sheet(tmp_path, {}, {"unit": ""})
    lines = p.read_text().split("\n"); lines.insert(3, "")          # a blank line between the two rows
    p.write_text("\n".join(lines))
    with pytest.raises(ps.SheetError) as e:
        ps.read_sheet(p, COMPOUNDS)
    assert "pmid15547448.csv:5: value without unit" in str(e.value)


def test_a_cell_with_a_line_break_is_an_error(tmp_path):
    assert ":3: a cell contains a line break" in errors(tmp_path, {"note": "first\nsecond"})


def test_row_key_is_stable_and_ignores_position(tmp_path):
    a = ps.read_sheet(sheet(tmp_path, {}), COMPOUNDS)[0]
    b = ps.read_sheet(sheet(tmp_path, {"group_label": "AVI/AVI"}, {}), COMPOUNDS)[1]
    assert a.line != b.line and a.key == b.key and len(a.key) == 12
    c = ps.read_sheet(sheet(tmp_path, {"threshold_kind": "recognition"}), COMPOUNDS)[0]
    assert c.key != a.key
    d = ps.read_sheet(sheet(tmp_path, {"value": "0.10", "note": "x", "checked": "human:CS:2026-11-12"}), COMPOUNDS)[0]
    assert d.key == a.key                       # what is measured, not what was found


def test_two_rows_for_the_same_result_are_an_error(tmp_path):
    assert ":4: same result as line 3 (group, stimulus, statistic and locator all equal)" in errors(tmp_path, {}, {"value": "0.10"})
