import csv, pathlib, subprocess, sys
import rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
TasteO = "https://w3id.org/tasteo/TASTEO_"
def T(l): return rdflib.URIRef(TasteO + l)

def graph():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml"); return g

def restrictions(g, cls, prop):
    out = set()
    for r in g.objects(cls, RDFS.subClassOf):
        if (r, OWL.onProperty, T(prop)) in g:
            out |= set(g.objects(r, OWL.someValuesFrom))
    return out

def test_rules_are_classes_with_agent_and_target_restrictions():
    g = graph()
    assert (T("0000411"), RDF.type, OWL.Class) in g
    assert (T("0000411"), RDFS.subClassOf, T("0000420")) in g        # suppression interaction
    assert restrictions(g, T("0000411"), "0000087") == {T("0000111")}  # agent sweetness
    assert restrictions(g, T("0000411"), "0000088") == {T("0000114")}  # target bitterness
    assert (T("0000419"), RDFS.subClassOf, T("0000421")) in g        # enhancement interaction
    assert (T("0000420"), RDFS.subClassOf, T("0000410")) in g

def test_no_rule_is_a_named_individual_in_the_release():
    g = graph()
    assert not [s for s in g.subjects(RDF.type, OWL.NamedIndividual)
                if str(s).startswith(TasteO + "00004")]

def test_effect_vocabulary_is_obsoleted_not_deleted():
    g = graph()
    for l in ("0000230", "0000231", "0000232"):
        assert (T(l), OWL.deprecated, rdflib.Literal(True)) in g
        assert str(next(g.objects(T(l), RDFS.label))).startswith("obsolete ")

def run_obs(tmp_path, text):
    tsv = tmp_path / "obs.tsv"; tsv.write_text(text)
    out = tmp_path / "interactions.ttl"
    r = subprocess.run([sys.executable, "scripts/interactions2rdf.py", str(tsv), str(out)],
                       cwd=ROOT, capture_output=True, text=True)
    return r, out

HEADER = "observation_id\trule\tdemonstrated_with\tcondition\tsource_type\tcitation\n"

def test_shipped_observations_convert_one_per_row(tmp_path):
    rows = list(csv.DictReader(open(ROOT / "src/interactions/observations.tsv"), delimiter="\t"))
    r = subprocess.run([sys.executable, "scripts/interactions2rdf.py",
                        "src/interactions/observations.tsv", str(tmp_path / "i.ttl")],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    g = rdflib.Graph(); g.parse(tmp_path / "i.ttl", format="turtle")
    typed = [s for s, o in g.subject_objects(RDF.type) if str(o).startswith(TasteO + "00004")]
    assert len(typed) == len(rows) >= 9
    for s in typed:
        assert (s, T("0000090"), None) in g and (s, T("0000095"), None) in g
        assert (s, rdflib.URIRef("http://www.w3.org/ns/prov#wasDerivedFrom"), None) in g

def test_unknown_rule_and_unimported_compound_are_rejected(tmp_path):
    """Review focus 2."""
    r, out = run_obs(tmp_path, HEADER + "x\tTASTEO:0000499\tCHEBI:17992|CHEBI:15854\tc\tliterature\tPMID:1\n")
    assert r.returncode == 1 and "TASTEO:0000499" in r.stderr and not out.exists()
    r, out = run_obs(tmp_path, HEADER + "x\tTASTEO:0000411\tCHEBI:17992|CHEBI:99999999\tc\tliterature\tPMID:1\n")
    assert r.returncode == 1 and "CHEBI:99999999" in r.stderr and not out.exists()

def test_v7_still_checks_target_after_rules_became_classes(tmp_path):
    """Review focus 4: explained_by must still be checked against the rule's target."""
    sheet = ("food_id,food_label,quality,level,phase,taster_group,source_type,source,explained_by\n"
             ",iyokan juice,sourness,slight,,,personal tasting,C. Sun,TASTEO:0000411\n")
    p = tmp_path / "p.csv"; p.write_text(sheet)
    r = subprocess.run([sys.executable, "scripts/profile2rdf.py", str(p), str(tmp_path / "p.ttl"),
                        "--gap-report", str(tmp_path / "g.md")], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 1 and "targets TASTEO:0000114" in r.stderr


def test_interaction_root_is_labelled_as_an_observation_class():
    g = graph()
    assert (T("0000410"), RDFS.label, rdflib.Literal("taste interaction observation")) in g
    defn = str(next(g.objects(T("0000411"), rdflib.URIRef("http://purl.obolibrary.org/obo/IAO_0000115"))))
    assert defn.startswith("An observation that"), defn
