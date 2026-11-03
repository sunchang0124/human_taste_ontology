import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
import resolve_compounds as rc  # noqa: E402

def fake_http(responses):
    """responses: list of (status, body) consumed in call order; records calls."""
    calls = []
    def http(url, data=None, headers=None):
        calls.append((url, data))
        return responses.pop(0)
    http.calls = calls
    return http

UNICHEM_HIT = json.dumps({"compounds": [{"standardInchiKey": "AIONOLUJZLIMTK-AWEZNQCLSA-N",
    "sources": [{"id": 1, "compoundId": "CHEMBL399121"}, {"id": 7, "compoundId": "CHEBI:28230"}, {"id": 22, "compoundId": "72281"}]}]})

def test_read_chemtastes_normalises_ids_and_star_cells():
    rows = rc.read_chemtastes(ROOT / "data/raw/kg/ChemTastesDB_database.xlsx")
    assert len(rows) == 4075
    first = rows[0]
    assert first["key"] == "chemtastes:0001" and first["cid"] == "320930" and first["cls"] == "Sweetness"
    starred = [r for r in rows if r["id"].rstrip("*^ ") == "3220"][0]
    assert starred["key"] == "chemtastes:3220" and starred["cid"] == "" and starred["cas"] == ""

def test_row_with_cid_goes_straight_to_unichem():
    http = fake_http([(200, UNICHEM_HIT)])
    out = rc.resolve([{"key": "chemtastes:0001", "name": "hesperetin", "cid": "72281", "smiles": "x", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    r = out["chemtastes:0001"]
    assert (r["cid"], r["cid_status"], r["chebi"], r["chembl"], r["inchikey"]) == \
           ("72281", "db", "CHEBI:28230", "CHEMBL399121", "AIONOLUJZLIMTK-AWEZNQCLSA-N")
    assert len(http.calls) == 1 and "unichem" in http.calls[0][0]

def test_row_without_cid_resolves_smiles_first():
    http = fake_http([(200, "1366\n"), (200, STEREO_DEFINED), (200, UNICHEM_HIT)])
    out = rc.resolve([{"key": "chemtastes:3217", "name": "x", "cid": "", "smiles": "NC1(CCCC1)C(O)=O", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    assert out["chemtastes:3217"]["cid"] == "1366" and out["chemtastes:3217"]["cid_status"] == "smiles"
    assert "pubchem" in http.calls[0][0] and "UndefinedAtomStereoCount" in http.calls[1][0]

def test_ambiguous_smiles_gets_no_cid():
    """Review focus 1: several CIDs for one SMILES is not a match."""
    http = fake_http([(200, "1366\n2901\n")])
    out = rc.resolve([{"key": "chemtastes:9999", "name": "x", "cid": "", "smiles": "C", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    assert out["chemtastes:9999"]["cid"] == "" and out["chemtastes:9999"]["cid_status"] == "ambiguous"
    assert len(http.calls) == 1

def test_pubchem_404_means_none():
    http = fake_http([(404, "Status: 404")])
    out = rc.resolve([{"key": "chemtastes:9998", "name": "x", "cid": "", "smiles": "C", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    assert out["chemtastes:9998"]["cid_status"] == "none"

def test_cached_rows_are_not_refetched():
    http = fake_http([])
    cache = {"chemtastes:0001": {"key": "chemtastes:0001", "name": "n", "cid": "72281", "cid_status": "db",
                                 "chebi": "CHEBI:28230", "chembl": "", "gtopdb": "", "inchikey": ""}}
    out = rc.resolve([{"key": "chemtastes:0001", "name": "n", "cid": "72281", "smiles": "", "inchikey": ""}],
                     cache=cache, http=http, sleep=0)
    assert out["chemtastes:0001"]["chebi"] == "CHEBI:28230" and http.calls == []

def test_inchikey_rows_use_the_inchikey_route():
    http = fake_http([(200, UNICHEM_HIT)])
    out = rc.resolve([{"key": "chembl:CHEMBL399121", "name": "", "cid": "", "smiles": "", "inchikey": "AIONOLUJZLIMTK-AWEZNQCLSA-N"}],
                     cache={}, http=http, sleep=0)
    assert out["chembl:CHEMBL399121"]["cid"] == "72281" and out["chembl:CHEMBL399121"]["chebi"] == "CHEBI:28230"
    assert b'"inchikey"' in http.calls[0][1]

def test_cid_zero_is_treated_as_missing():
    http = fake_http([(404, "Status: 404")])
    out = rc.resolve([{"key": "gtopdb:707", "name": "Ca2+", "cid": "0", "smiles": "[Ca+2]", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    assert out["gtopdb:707"]["cid"] == "" and out["gtopdb:707"]["cid_status"] == "none"
    assert "pubchem" in http.calls[0][0]          # it tried the SMILES route, not UniChem with 0

STEREO_UNDEFINED = json.dumps({"PropertyTable": {"Properties": [{"CID": 14558756, "UndefinedAtomStereoCount": 9, "UndefinedBondStereoCount": 0}]}})
STEREO_DEFINED = json.dumps({"PropertyTable": {"Properties": [{"CID": 1366, "UndefinedAtomStereoCount": 0, "UndefinedBondStereoCount": 0}]}})

def test_smiles_hit_with_undefined_stereo_is_ambiguous_and_keeps_the_flat_cid():
    """Review focus 1 on real data: ChemTastesDB SMILES carry no stereochemistry, so
    PubChem's single hit is the stereo-unspecified parent, which may stand for
    several isomers that taste differently. It is not the claim compound."""
    http = fake_http([(200, "14558756\n"), (200, STEREO_UNDEFINED)])
    out = rc.resolve([{"key": "chemtastes:0100", "name": "x", "cid": "", "smiles": "OC1CCCCC1O", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    r = out["chemtastes:0100"]
    assert (r["cid"], r["cid_status"], r["flat_cid"]) == ("", "ambiguous", "14558756")
    assert len(http.calls) == 2                      # no UniChem call for an ambiguous row

def test_smiles_hit_with_defined_stereo_is_kept():
    http = fake_http([(200, "1366\n"), (200, STEREO_DEFINED), (200, UNICHEM_HIT)])
    out = rc.resolve([{"key": "chemtastes:3217", "name": "x", "cid": "", "smiles": "NC1(CCCC1)C(O)=O", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    assert out["chemtastes:3217"]["cid"] == "1366" and out["chemtastes:3217"]["cid_status"] == "smiles"
    assert out["chemtastes:3217"]["flat_cid"] == ""
