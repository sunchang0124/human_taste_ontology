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
    msg = errors(tmp_path, {"result_type": "intensity", "threshold_kind": "", "rule": "HTO:0000411"})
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
