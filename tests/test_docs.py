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
