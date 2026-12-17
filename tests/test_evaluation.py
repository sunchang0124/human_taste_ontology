"""The related-resource comparison: every cell sourced, the TasteO row computed."""
import csv, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "evaluation"))
import comparison_md as cm

TSV = ROOT / "docs" / "evaluation" / "comparison.tsv"


def rows():
    return list(csv.DictReader(open(TSV, newline=""), delimiter="\t"))


def test_every_comparison_cell_has_a_source():
    r = rows()
    resources = {x["resource"] for x in r}
    assert len(resources) == 12 and len(r) == 72
    for x in r:
        assert x["dimension"] in cm.DIMENSIONS, x
        assert re.match(r"^(https?://|10\.\d{4,9}/)", x["source"]), x
        assert re.match(r"^20\d\d-\d\d-\d\d$", x["read_on"]), x
        if x["dimension"] == "licence":
            assert x["value"].strip()
        else:
            assert x["value"] in ("yes", "partial", "no"), x
        if x["value"] == "partial":
            assert len(x["note"].strip()) > 30, x
    assert {(x["resource"], x["dimension"]) for x in r} == {(a, d) for a in resources for d in cm.DIMENSIONS}
    assert "Human Taste Ontology" not in resources and "TasteO" not in resources


def test_hto_row_is_derived_from_the_build():
    row = cm.hto_row()
    assert set(row) == set(cm.DIMENSIONS)
    for d in cm.DIMENSIONS[:-1]:
        value, basis = row[d]
        assert value in ("yes", "partial", "no") and re.search(r"\d", basis), (d, basis)
    assert row["licence"][0] == "CC BY 4.0 / BY-SA 4.0"
    assert all(v[0] == "yes" for d, v in row.items() if d != "licence")


def test_hto_row_says_no_when_the_graph_has_nothing(tmp_path):
    empty = tmp_path / "empty.ttl"; empty.write_text("")
    row = cm.hto_row(kg_files=[empty], instance_files=[empty])
    assert row["receptors"][0] == "no" and row["tasting event"][0] == "no" and row["evidence"][0] == "no"


def test_comparison_md_is_current_and_shows_all_nine_rows():
    text = (ROOT / "docs" / "evaluation" / "comparison.md").read_text()
    assert text == cm.render()
    table = [l for l in text.splitlines() if l.startswith("| ")]
    assert sum(1 for l in table if not l.startswith("| Resource") and not l.startswith("|---")) >= 9
    assert "| **TasteO (this work)** |" in text and "CC BY-NC-ND 4.0" in text
    assert (ROOT / "paper" / "figures" / "comparison.tex").read_text() == cm.latex()


def test_cq21_answer_file_is_the_query_output():
    sys.path.insert(0, str(ROOT / "scripts" / "evaluation"))
    import cq21_table as ct
    found = ct.rows()
    assert len(found) > 0
    assert (ROOT / "docs" / "evaluation" / "cq21.md").read_text() == ct.markdown(found)
    assert (ROOT / "paper" / "figures" / "cq21.tex").read_text() == ct.latex(found)
    tex = ct.latex(found)
    assert tex.count("\\\\") == 1 + sum(1 for d in found if d["statistic"] == "mean")
    assert all(d["pmid"].isdigit() for d in found)
