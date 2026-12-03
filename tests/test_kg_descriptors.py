import pathlib, sys, openpyxl, pytest
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
from descriptors import tokenise, load_map, classify, UnmappedDescriptor  # noqa: E402

def test_tokeniser_splits_on_separators_and_strips_codes_and_intensifiers():
    assert tokenise("Sweet(2); Slightly sweet") == ["sweet", "sweet"]
    assert tokenise("Sweet/Bitter") == ["sweet", "bitter"]
    assert tokenise("Heating, pungent, and tingling") == ["heating", "pungent", "tingling"]
    assert tokenise("Sour > Astringent > Umami > Bitter") == ["sour", "astringent", "umami", "bitter"]
    assert tokenise("Bitter with sweet aftertaste") == ["bitter", "sweet aftertaste"]
    assert tokenise("Umami (neutral); Umami(6.0)") == ["umami", "umami"]
    assert tokenise("Non-sweet (menthol)") == ["non-sweet", "menthol"]

def test_classify_turns_tokens_into_quality_polarity_pairs():
    m = load_map()
    assert classify("Sweet/Bitter", m) == {("0000111", "present"), ("0000114", "present")}
    assert classify("Non-sweet; Bitter", m) == {("0000111", "absent"), ("0000114", "present")}
    assert classify("Tasteless", m) == {("0000110", "absent")}
    assert classify("Cooling", m) == {("0000143", "present")}
    assert classify("Non-sweet (menthol)", m) == {("0000111", "absent")}   # menthol is skipped

def test_unmapped_token_raises():
    with pytest.raises(UnmappedDescriptor) as e:
        classify("Chalky", load_map())
    assert "chalky" in str(e.value)

def test_every_descriptor_in_the_shipped_spreadsheet_is_mapped():
    """The map is complete for ChemTastesDB v2.1; a new release that adds a
    token fails here before it fails the converter."""
    wb = openpyxl.load_workbook(ROOT / "data/raw/kg/ChemTastesDB_database.xlsx", read_only=True)
    ws = wb.worksheets[0]; rows = ws.iter_rows(values_only=True); next(rows)
    m = load_map(); unmapped = set()
    for r in rows:
        if r[0] is None: continue
        for tok in tokenise(str(r[5])):
            if tok not in m: unmapped.add(tok)
    assert not unmapped, sorted(unmapped)

def test_common_compound_node_policy():
    from kg_common import compound_node, PUBCHEM
    ids = {"chemtastes:0001": {"cid": "320930", "chebi": "CHEBI:5660"},
           "chemtastes:0002": {"cid": "126862", "chebi": ""},
           "chemtastes:0003": {"cid": "", "chebi": ""}}
    assert str(compound_node("chemtastes:0001", ids)) == "http://purl.obolibrary.org/obo/CHEBI_5660"
    assert str(compound_node("chemtastes:0002", ids)) == PUBCHEM + "126862"
    assert str(compound_node("chemtastes:0003", ids)) == "https://w3id.org/tasteo/data/compound/chemtastes/0003"
    assert str(compound_node("gtopdb:12496", {}, fallback_cid="4813")) == PUBCHEM + "4813"

def test_pubchem_cid_zero_means_no_cid():
    """GtoPdb writes PubChem CID 0 for ligands PubChem does not hold (ions,
    peptides, nanobodies); 0 is not a compound and must not become one node."""
    from kg_common import compound_node
    assert str(compound_node("gtopdb:707", {}, fallback_cid="0")) == "https://w3id.org/tasteo/data/compound/gtopdb/707"
    assert str(compound_node("gtopdb:707", {"gtopdb:707": {"cid": "0", "chebi": ""}})) == "https://w3id.org/tasteo/data/compound/gtopdb/707"
