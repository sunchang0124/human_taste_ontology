import pathlib, subprocess, sys, rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
HTO = "https://w3id.org/tasteo/HTO_"
PREFIX = f"@prefix hto: <{HTO}> . @prefix prov: <http://www.w3.org/ns/prov#> . @prefix ex: <https://w3id.org/tasteo/data/> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n"
GOOD = PREFIX + """ex:c1 a hto:0000430 ; hto:0000601 <http://purl.obolibrary.org/obo/CHEBI_17992> ; hto:0000602 hto:0000111 ;
  hto:0000093 "s" ; hto:0000094 hto:0000245 ; prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366> ; prov:wasAttributedTo <https://w3id.org/tasteo/data/agent/chemtastesdb> .
ex:r1 a hto:0000434 ; hto:0000601 <http://purl.obolibrary.org/obo/CHEBI_46261> ; hto:0000609 <https://identifiers.org/hgnc/9584> ; hto:0000610 "agonist" ;
  hto:0000611 "5.68"^^xsd:decimal ; hto:0000612 "pEC50" ; hto:0000093 "s" ; hto:0000094 hto:0000245 ; prov:wasDerivedFrom <https://identifiers.org/pubmed:15723792> ; prov:wasAttributedTo <https://w3id.org/tasteo/data/agent/gtopdb> .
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


# --- group result claims (Perception-evidence KG) ---
GROUP = PREFIX + """ex:t1 a hto:0000437 ; hto:0000614 ex:g1 ; hto:0000615 ex:s1 ; hto:0000616 "0.579"^^xsd:decimal ; hto:0000617 "mean" ;
  hto:0000618 "0.10"^^xsd:decimal ; hto:0000619 "SE" ; hto:0000620 "mM" ; hto:0000622 "Table 2" ; hto:0000628 "detection" ;
  hto:0000601 <http://purl.obolibrary.org/obo/CHEBI_8502> ; hto:0000602 hto:0000114 ;
  hto:0000093 "PMID:15547448" ; hto:0000094 hto:0000241 ; prov:wasDerivedFrom <https://identifiers.org/pubmed:15547448> ; prov:wasAttributedTo <https://orcid.org/0000-0000-0000-0000> .
ex:d1 a hto:0000439 ; hto:0000614 ex:g1 ; hto:0000615 ex:s1 ; hto:0000616 "17"^^xsd:decimal ; hto:0000617 "count" ; hto:0000620 "participants" ;
  hto:0000622 "Table 1" ; hto:0000627 hto:0000012 ;
  hto:0000093 "PMID:15547448" ; hto:0000094 hto:0000241 ; prov:wasDerivedFrom <https://identifiers.org/pubmed:15547448> ; prov:wasAttributedTo <https://orcid.org/0000-0000-0000-0000> .
"""

def test_well_formed_group_results_conform(tmp_path):
    r = run(tmp_path, GROUP); assert r.returncode == 0, r.stdout + r.stderr

def test_group_result_without_locator_or_unit_violates(tmp_path):
    r = run(tmp_path, GROUP.replace('hto:0000622 "Table 2" ; ', ''))
    assert r.returncode == 1 and "0000622" in r.stdout
    r = run(tmp_path, GROUP.replace('hto:0000620 "mM" ; ', ''))
    assert r.returncode == 1 and "0000620" in r.stdout
    r = run(tmp_path, GROUP.replace('"0.579"^^xsd:decimal', '"about 0.6"'))
    assert r.returncode == 1 and "0000616" in r.stdout

def test_dispersion_value_and_type_must_occur_together(tmp_path):
    r = run(tmp_path, GROUP.replace('hto:0000619 "SE" ; ', ''))
    assert r.returncode == 1 and "dispersion value and dispersion type must occur together" in r.stdout
    r = run(tmp_path, GROUP.replace('hto:0000618 "0.10"^^xsd:decimal ; ', ''))
    assert r.returncode == 1 and "dispersion value and dispersion type must occur together" in r.stdout

def test_threshold_claim_needs_kind_compound_and_quality(tmp_path):
    for gone, name in (('hto:0000628 "detection" ;', "0000628"), ('hto:0000601 <http://purl.obolibrary.org/obo/CHEBI_8502> ; ', "0000601"), ('hto:0000602 hto:0000114 ;', "0000602")):
        assert gone in GROUP
        r = run(tmp_path, GROUP.replace(gone, '')); assert r.returncode == 1 and name in r.stdout, name
    r = run(tmp_path, GROUP.replace('"detection"', '"absolute"')); assert r.returncode == 1 and "0000628" in r.stdout

def test_distribution_claim_needs_a_status(tmp_path):
    r = run(tmp_path, GROUP.replace('hto:0000627 hto:0000012 ;', ''))
    assert r.returncode == 1 and "0000627" in r.stdout
