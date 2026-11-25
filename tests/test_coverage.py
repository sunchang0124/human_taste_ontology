"""Literature coverage: taste descriptors of recent sensory papers against the HTO lexicon."""
import csv, pathlib, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import coverage as cov

SHEET = ROOT / "data" / "raw" / "coverage" / "descriptors.tsv"
PAPERS = ROOT / "data" / "raw" / "coverage" / "papers.tsv"
LEX = {"sweetness": "HTO:0000111", "sweet": "HTO:0000111", "saltiness": "HTO:0000113", "salty": "HTO:0000113",
       "aftertaste": "HTO:0000152", "bitter": "HTO:0000114"}


def test_coverage_matches_whole_descriptors_only():
    assert cov.match_exact("Sweet", LEX) == "HTO:0000111"
    assert cov.match_exact("  sweet ", LEX) == "HTO:0000111"
    assert cov.match_exact("bittersweet", LEX) is None
    assert cov.match_exact("basalt", LEX) is None
    assert cov.match_exact("salt", LEX) is None
    assert cov.match_exact("sweet aroma", LEX) is None
    assert cov.match_exact("sweet aftertaste", LEX) is None
    assert cov.match_exact("After-taste", {"after taste": "HTO:0000152"}) == "HTO:0000152"


def test_lexicon_holds_labels_and_exact_synonyms_of_taste_qualities_only():
    lex = cov.lexicon(ROOT / "hto.owl")
    assert lex["sweetness"] == "HTO:0000111" and lex["astringency"] == "HTO:0000141"
    assert lex["sweet"] == "HTO:0000111" and lex["astringent"] == "HTO:0000141"
    assert "taster group" not in lex and "general population" not in lex   # not a taste quality
    assert "taste" not in lex and "flavour" not in lex
    assert "acid" not in lex and cov.lexicon(ROOT / "hto.owl", "related")["acid"] == "HTO:0000112"
    assert "sweet" not in cov.lexicon(ROOT / "hto.owl", "label")


def _rows(path):
    return list(csv.DictReader(open(path, newline=""), delimiter="\t"))


def test_every_descriptor_row_has_a_locator_and_a_registered_paper():
    papers = {r["pmid"] for r in _rows(PAPERS)}
    rows = _rows(SHEET)
    assert len(papers) == 30 and len(rows) > 100
    assert {r["pmid"] for r in rows} <= papers
    for r in rows:
        assert r["descriptor"].strip() and r["locator"].strip(), r
        assert r["match"] in cov.MATCH, r
    assert cov.problems(SHEET, PAPERS, ROOT / "hto.owl") == []


def test_a_typed_exact_match_that_the_lexicon_does_not_support_is_a_problem(tmp_path):
    p = tmp_path / "d.tsv"
    head = "pmid\tdescriptor\tlocator\tmodality\thto_term\tmatch\tnote\n"
    pid = _rows(PAPERS)[0]["pmid"]
    p.write_text(head + f"{pid}\tbittersweet\tt1\ttaste\tHTO:0000111\texact\t\n")
    assert any("bittersweet" in x for x in cov.problems(p, PAPERS, ROOT / "hto.owl"))
    p.write_text(head + f"{pid}\tsweet\tt1\ttaste\t\tnone\t\n")
    assert any("has an exact match" in x for x in cov.problems(p, PAPERS, ROOT / "hto.owl"))
    p.write_text(head + f"{pid}\tfruity\tt1\taroma\t\tout of scope\t\n")
    assert any("say why" in x for x in cov.problems(p, PAPERS, ROOT / "hto.owl"))
    p.write_text(head + f"{pid}\tharsh\tt1\ttaste\tHTO:9999999\tbroader\tx\n")
    assert any("HTO:9999999" in x for x in cov.problems(p, PAPERS, ROOT / "hto.owl"))


def test_out_of_scope_rows_say_why():
    for r in _rows(SHEET):
        if r["match"] == "out of scope":
            assert r["note"].strip(), r


def test_report_counts_equal_the_sheet():
    c = cov.coverage(SHEET)
    rows = _rows(SHEET)
    for m in cov.MATCH:
        assert c["counts"][m] == sum(1 for r in rows if r["match"] == m)
    assert c["in_scope"] == sum(c["counts"][m] for m in cov.IN_SCOPE)
    text = (ROOT / "docs" / "evaluation" / "coverage.md").read_text()
    assert text == cov.report(SHEET, PAPERS, ROOT / "hto.owl")
    assert f"| exact | {c['counts']['exact']} |" in text and f"of {c['in_scope']} in-scope" in text


def test_counts_on_a_small_sheet(tmp_path):
    p = tmp_path / "d.tsv"
    p.write_text("pmid\tdescriptor\tlocator\tmodality\thto_term\tmatch\tnote\n"
                 "1\tsweet\tt1\ttaste\tHTO:0000111\texact\t\n1\tharsh\tt1\ttaste\tHTO:0000100\tbroader\tx\n"
                 "2\tharsh\tt1\ttaste\tHTO:0000100\tbroader\tx\n2\tHarsh\tt2\ttaste\t\tnone\t\n2\tgreen\tt1\taroma\t\tout of scope\taroma\n"
                 "1\tsoapy\tt1\ttaste\t\tnone\t\n2\tSoapy\tt1\ttaste\t\tnone\t\n")
    c = cov.coverage(p)
    assert c["counts"] == {"exact": 1, "related": 0, "broader": 2, "none": 3, "out of scope": 1}
    assert c["in_scope"] == 6 and c["papers"] == 2
    assert c["misses"][0] == ("soapy", 2, 2)      # descriptor, rows, papers — case-folded


def test_a_taste_word_filed_under_aftertaste_is_broader_not_exact(tmp_path):
    """Review finding I2: 'sweet' listed as an aftertaste is a sweet aftertaste,
    which HTO covers only through the parent term aftertaste."""
    pid = _rows(PAPERS)[0]["pmid"]
    p = tmp_path / "d.tsv"
    head = "pmid\tdescriptor\tlocator\tmodality\thto_term\tmatch\tnote\n"
    p.write_text(head + f"{pid}\tsweet\tt1\taftertaste\t\tnone\t\n{pid}\tAcid\tt1\taftertaste\t\tnone\t\n"
                        f"{pid}\tAftertaste\tt1\taftertaste\t\tnone\t\n{pid}\tsweet\tt1\ttaste\t\tnone\t\n")
    cov.assign(p, ROOT / "hto.owl")
    got = [(r["hto_term"], r["match"]) for r in cov.read(p)]
    assert got == [("HTO:0000152", "broader"), ("HTO:0000152", "broader"), ("HTO:0000152", "exact"), ("HTO:0000111", "exact")]
    assert all(r["note"] for r in cov.read(p)[:2])
    assert cov.problems(p, PAPERS, ROOT / "hto.owl") == []
    p.write_text(head + f"{pid}\tsweet\tt1\taftertaste\tHTO:0000111\texact\t\n")
    assert any("aftertaste" in x for x in cov.problems(p, PAPERS, ROOT / "hto.owl"))


def test_no_aftertaste_row_of_the_sheet_is_scored_as_a_basic_taste():
    for r in _rows(SHEET):
        if r["modality"] == "aftertaste" and r["match"] in ("exact", "related"):
            assert r["hto_term"] == "HTO:0000152", r
