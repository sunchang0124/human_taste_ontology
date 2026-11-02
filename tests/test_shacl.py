import pathlib, subprocess, sys, rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
HTO = "http://purl.obolibrary.org/obo/HTO_"
PREFIX = f"@prefix hto: <{HTO}> . @prefix prov: <http://www.w3.org/ns/prov#> . @prefix ex: <https://w3id.org/hto/data/> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n"
GOOD = PREFIX + """ex:c1 a hto:0000430 ; hto:0000601 <http://purl.obolibrary.org/obo/CHEBI_17992> ; hto:0000602 hto:0000111 ;
  hto:0000093 "s" ; hto:0000094 hto:0000245 ; prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366> ; prov:wasAttributedTo <https://w3id.org/hto/data/agent/chemtastesdb> .
ex:r1 a hto:0000434 ; hto:0000601 <http://purl.obolibrary.org/obo/CHEBI_46261> ; hto:0000609 <https://identifiers.org/hgnc/9584> ; hto:0000610 "agonist" ;
  hto:0000611 "5.68"^^xsd:decimal ; hto:0000612 "pEC50" ; hto:0000093 "s" ; hto:0000094 hto:0000245 ; prov:wasDerivedFrom <https://identifiers.org/pubmed:15723792> ; prov:wasAttributedTo <https://w3id.org/hto/data/agent/gtopdb> .
"""

def run(tmp_path, ttl):
    p = tmp_path / "g.ttl"; p.write_text(ttl)
    return subprocess.run([sys.executable, "scripts/shacl_check.py", str(p)], cwd=ROOT, capture_output=True, text=True)

def test_well_formed_claims_conform(tmp_path):
    r = run(tmp_path, GOOD); assert r.returncode == 0, r.stdout + r.stderr

def test_claim_without_evidence_type_is_reported(tmp_path):
    bad = GOOD.replace("hto:0000094 hto:0000245 ; prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366>", "prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366>")
    r = run(tmp_path, bad); assert r.returncode == 1 and "0000094" in r.stdout

def test_subclass_instances_are_checked_against_the_parent_shape(tmp_path):
    """D-K7: an HTO:0000434 instance must satisfy the HTO:0000433 and HTO:0000440 shapes."""
    bad = GOOD.replace('hto:0000609 <https://identifiers.org/hgnc/9584> ;', '')
    r = run(tmp_path, bad); assert r.returncode == 1 and "0000609" in r.stdout

def test_quality_outside_the_quality_block_is_reported(tmp_path):
    r = run(tmp_path, GOOD.replace("hto:0000602 hto:0000111", "hto:0000602 hto:0000241"))
    assert r.returncode == 1 and "0000602" in r.stdout

def test_potency_value_without_type_is_reported(tmp_path):
    r = run(tmp_path, GOOD.replace('hto:0000612 "pEC50" ;', ''))
    assert r.returncode == 1 and "potency" in r.stdout.lower()

def test_shipped_graphs_conform():
    r = subprocess.run([sys.executable, "scripts/shacl_check.py"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-3000:]
