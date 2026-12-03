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
    assert "(itself under `TASTEO:0000420`" not in text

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

# --- Perception-evidence KG ---
def _metric(name):
    import re
    text = (ROOT / "docs" / "qa" / "metrics.md").read_text()
    return re.search(rf"^\| {re.escape(name)} \| (\d+)", text, re.M).group(1)

def test_readme_names_the_perception_graph_and_its_check_rule():
    readme = (ROOT / "README.md").read_text()
    assert "kg/perception.ttl" in readme and "make verify-published" in readme
    assert "twenty-four competency questions" in readme and "twenty competency questions" not in readme
    kg = (ROOT / "kg" / "README.md").read_text()
    assert "perception.ttl" in kg and "TASTEO:0000241" in kg and "ECO:0000269" in kg
    assert "machine:" in kg and "human:" in kg and "cq21" in kg and "docs/kg/perception-gaps.md" in kg
    assert "twenty-four competency questions" in kg

def test_findings_section_11_counts_match_metrics():
    text = (ROOT / "docs" / "findings.md").read_text()
    assert "## 11." in text
    section = text.split("## 11.", 1)[1]
    for name in ("group threshold claims", "group intensity claims", "taster status distribution claims",
                 "claims checked by machine", "claims checked by a person", "rows awaiting a human check", "sheet rows"):
        assert f"{_metric(name)} {name}" in section, f"§11 must quote '{_metric(name)} {name}' as in docs/qa/metrics.md"
    for needle in ("PMID:15723792", "PMID:37242298", "PMID:12595690", "PMID:18209019", "Yeo", "(144)", "figure"):
        assert needle in section, needle

def test_findings_no_longer_describe_the_retired_published_path_as_current():
    text = (ROOT / "docs" / "findings.md").read_text()
    assert "data/rdf/published.ttl`)." not in text
    assert "Retired in November 2026" in text.split("## 3.", 1)[1].split("## 4.", 1)[0]
    assert "twenty-four competency questions" in text

def test_schema_shows_group_result_claims():
    text = (ROOT / "docs" / "schema.md").read_text()
    assert "TASTEO:0000436 group result claim" in text and "reported for group" in text
