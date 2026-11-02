import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
import resolve_references as rr  # noqa: E402

ACTON = "Acton, E. M., & Stone, H. (1976). Potential new artificial Sweetener from study of structure-taste relationships. Science, 193(4253), 584-586."
HIT = {"DOI": "10.1126/science.959816", "title": ["Potential New Artificial Sweetener from Study of Structure-Taste Relationships"],
       "issued": {"date-parts": [[1976, 8, 13]]}}

def test_ref_code_strips_record_locators():
    assert rr.ref_code("Kinghorn2010_(15)/[276]") == "Kinghorn2010"
    assert rr.ref_code("Belitz2009_[948]") == "Belitz2009"
    assert rr.ref_code("Dagan-Wiener2017") == "Dagan-Wiener2017"
    assert rr.ref_code("Arnoldi1995_((-)-1)") == "Arnoldi1995"

def test_match_requires_title_inside_citation_and_same_year():
    assert rr.match(ACTON, HIT)
    assert not rr.match(ACTON, {**HIT, "issued": {"date-parts": [[1977]]}})
    assert not rr.match(ACTON, {**HIT, "title": ["Something else entirely"]})

def test_resolve_all_marks_auto_and_unmatched():
    def http(url, data=None, headers=None):
        body = {"message": {"items": [HIT]}} if "Acton" in url else {"message": {"items": []}}
        return 200, json.dumps(body)
    out = rr.resolve_all([{"code": "Acton1976", "citation": ACTON},
                          {"code": "Belitz2009", "citation": "Belitz, H.-D. (2009). Food chemistry. Springer."}],
                         http=http, sleep=0)
    assert out[0]["doi"] == "10.1126/science.959816" and out[0]["status"] == "auto"
    assert out[1]["doi"] == "" and out[1]["status"] == "unmatched"

def test_shipped_reference_table_covers_every_code_in_the_database():
    import resolve_compounds as rc
    codes = {rr.ref_code(t.strip()) for r in rc.read_chemtastes(ROOT / "data/raw/kg/ChemTastesDB_database.xlsx")
             for t in r["refs"].split(";") if t.strip()}
    table = {r["code"] for r in rr.load_table(ROOT / "src/kg/chemtastes_references.tsv")}
    assert codes <= table, sorted(codes - table)[:20]
