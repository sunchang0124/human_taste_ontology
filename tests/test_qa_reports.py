"""External quality reports: OOPS!, FOOPS!, reasoning time."""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "qa"))
import oops, foops, reasoning

VERSION = "https://w3id.org/tasteo/2.1.0"
RESPONSE = """<?xml version="1.0"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:oops="http://oops.linkeddata.es/def#">
  <rdf:Description rdf:about="http://oops.linkeddata.es/data/a">
    <rdf:type rdf:resource="http://oops.linkeddata.es/def#pitfall"/>
    <oops:hasCode>P11</oops:hasCode><oops:hasName>Missing domain or range in properties</oops:hasName>
    <oops:hasImportanceLevel>Important</oops:hasImportanceLevel>
    <oops:hasNumberAffectedElements rdf:datatype="http://www.w3.org/2001/XMLSchema#integer">2</oops:hasNumberAffectedElements>
    <oops:hasAffectedElement>https://w3id.org/tasteo/TASTEO_0000092</oops:hasAffectedElement>
    <oops:hasAffectedElement>https://w3id.org/tasteo/TASTEO_0000091</oops:hasAffectedElement>
  </rdf:Description>
  <rdf:Description rdf:about="http://oops.linkeddata.es/data/b">
    <rdf:type rdf:resource="http://oops.linkeddata.es/def#pitfall"/>
    <oops:hasCode>P08</oops:hasCode><oops:hasName>Missing annotations</oops:hasName>
    <oops:hasImportanceLevel>Minor</oops:hasImportanceLevel>
    <oops:hasNumberAffectedElements rdf:datatype="http://www.w3.org/2001/XMLSchema#integer">1</oops:hasNumberAffectedElements>
  </rdf:Description>
</rdf:RDF>"""


def test_oops_response_is_read_by_code_level_and_element():
    found = oops.pitfalls(RESPONSE)
    assert [p["code"] for p in found] == ["P08", "P11"]
    assert found[1]["level"] == "Important" and found[1]["cases"] == 2
    assert found[1]["elements"] == ["https://w3id.org/tasteo/TASTEO_0000091", "https://w3id.org/tasteo/TASTEO_0000092"]


def test_an_important_pitfall_needs_a_written_decision_and_a_minor_one_does_not():
    runs = [{"label": "x", "date": "2026-11-25", "pitfalls": oops.pitfalls(RESPONSE)}]
    assert oops.unexplained(runs, {}) == ["P11"]
    assert oops.unexplained(runs, {"P11": "Annotation properties have no domain by design."}) == []
    assert oops.unexplained(runs, {"P11": "  "}) == ["P11"]


def test_oops_request_does_not_carry_the_creator_name():
    body = oops.request_body("<a>\n  <dc:creator>Some Person</dc:creator>\n  <b/></a>").decode()
    assert "Some Person" not in body and "<b/>" in body and "<OutputFormat>RDF/XML</OutputFormat>" in body


def test_oops_report_has_no_unexplained_critical_pitfall():
    assert oops.unexplained(oops.load_runs(), oops.load_explained()) == []


def test_an_unavailable_service_is_reported_as_not_run_never_as_clean():
    text = oops.report([{"label": "first", "date": "2026-11-25", "unavailable": "the service did not answer (503)."}], VERSION, {})
    assert "Not run" in text and "No pitfalls reported" not in text


def test_foops_upload_copy_has_no_personal_details():
    owl = (ROOT / "tasteo.owl").read_text()
    stripped = foops.without_personal_details(owl)
    assert "orcid.org" not in stripped and "Chang" not in stripped
    assert "dcterms:license" in stripped and "TASTEO_0000111" in stripped


def test_qa_reports_carry_a_service_date_and_ontology_version():
    for name in ("oops.md", "foops.md", "reasoning.md"):
        text = (ROOT / "docs" / "qa" / name).read_text()
        assert VERSION in text, name
        assert re.search(r"20\d\d-\d\d-\d\d", text.replace(VERSION, "")), name


def test_foops_report_rows_match_the_saved_responses():
    runs = foops.load_runs()
    text = (ROOT / "docs" / "qa" / "foops.md").read_text()
    assert len(runs) >= 2
    for r in runs:
        assert f"| {r['label']} | {r['date']} |" in text
        assert f"{round(100 * r['result']['overall_score'])}%" in text


def test_reasoning_report_states_runs_machine_and_axioms():
    text = reasoning.report([1.0, 2.0, 4.0], VERSION, "test machine", "2026-11-25", 428)
    assert "| 2.00 | 1.00 | 4.00 |" in text and "3 runs" in text and "428 logical axioms" in text and "test machine" in text
    assert "(0 logical axioms)" not in (ROOT / "docs" / "qa" / "reasoning.md").read_text()


def test_no_upload_to_either_service_carries_personal_details_of_the_real_ontology():
    """Review finding C3: the OOPS! request stripped only an old form of the
    creator annotation and sent the name and ORCID in the current header."""
    owl = (ROOT / "tasteo.owl").read_text()
    assert "orcid.org" in owl and "Chang" in owl          # the header does carry them
    for body in (oops.request_body(owl).decode(), foops.without_personal_details(owl)):
        for needle in ("Chang", "orcid.org", "Sun, C.", "sunchang0124"):
            assert needle not in body, needle
        assert "TASTEO_0000111" in body and "dcterms:license" in body


def test_foops_report_groups_the_remaining_failures_by_cause():
    text = (ROOT / "docs" / "qa" / "foops.md").read_text()
    assert "removed from the uploaded copy" in text and "FIND1 asks" not in text
    assert "content negotiation" not in text
