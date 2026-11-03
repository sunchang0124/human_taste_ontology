"""Documentation must describe the build that exists."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent

def test_findings_cq_table_matches_v2():
    text = (ROOT / "docs" / "findings.md").read_text()
    assert "cq15" in text and "cq16" in text
    assert "fourteen competency questions" not in text
    assert "nine interaction-rule individuals" not in text
    assert "sixteen competency questions" in text

def test_readme_does_not_invert_the_interaction_hierarchy():
    text = (ROOT / "README.md").read_text()
    assert "(itself under `HTO:0000420`" not in text

def test_kg_readme_states_both_licences_and_the_evidence_caveat():
    text = (ROOT / "kg" / "README.md").read_text()
    assert "CC BY 4.0" in text and "CC BY-SA 4.0" in text
    assert "database record" in text and "ECO:0000311" in text
    assert "cq17" in text

def test_findings_has_a_kg_section_with_resolution_numbers():
    text = (ROOT / "docs" / "findings.md").read_text()
    assert "## 10." in text and "compound_ids.tsv" in text and "Crossref" in text
    assert "NonCommercial" in text          # the licence contradiction is on record

def test_root_readme_points_at_the_kg():
    text = (ROOT / "README.md").read_text()
    assert "kg/tastant-chemtastes.ttl" in text and "kg/tastant-receptors.ttl" in text and "make kg" in text
