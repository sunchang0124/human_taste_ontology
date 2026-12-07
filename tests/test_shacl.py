import pathlib, subprocess, sys, rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
TasteO = "https://w3id.org/tasteo/TASTEO_"
PREFIX = f"@prefix tasteo: <{TasteO}> . @prefix prov: <http://www.w3.org/ns/prov#> . @prefix ex: <https://w3id.org/tasteo/data/> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n"
GOOD = PREFIX + """ex:c1 a tasteo:0000430 ; tasteo:0000601 <http://purl.obolibrary.org/obo/CHEBI_17992> ; tasteo:0000602 tasteo:0000111 ;
  tasteo:0000093 "s" ; tasteo:0000094 tasteo:0000245 ; prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366> ; prov:wasAttributedTo <https://w3id.org/tasteo/data/agent/chemtastesdb> .
ex:r1 a tasteo:0000434 ; tasteo:0000601 <http://purl.obolibrary.org/obo/CHEBI_46261> ; tasteo:0000609 <https://identifiers.org/hgnc/9584> ; tasteo:0000610 "agonist" ;
  tasteo:0000611 "5.68"^^xsd:decimal ; tasteo:0000612 "pEC50" ; tasteo:0000093 "s" ; tasteo:0000094 tasteo:0000245 ; prov:wasDerivedFrom <https://identifiers.org/pubmed:15723792> ; prov:wasAttributedTo <https://w3id.org/tasteo/data/agent/gtopdb> .
"""

def run(tmp_path, ttl):
    p = tmp_path / "g.ttl"; p.write_text(ttl)
    return subprocess.run([sys.executable, "scripts/shacl_check.py", str(p)], cwd=ROOT, capture_output=True, text=True)

def test_well_formed_claims_conform(tmp_path):
    r = run(tmp_path, GOOD); assert r.returncode == 0, r.stdout + r.stderr

def test_claim_without_evidence_type_is_reported(tmp_path):
    bad = GOOD.replace("tasteo:0000094 tasteo:0000245 ; prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366>", "prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366>")
    r = run(tmp_path, bad); assert r.returncode == 1 and "0000094" in r.stdout

def test_subclass_instances_are_checked_against_the_parent_shape(tmp_path):
    """D-K7: an TASTEO:0000434 instance must satisfy the TASTEO:0000433 and TASTEO:0000440 shapes."""
    bad = GOOD.replace('tasteo:0000609 <https://identifiers.org/hgnc/9584> ;', '')
    r = run(tmp_path, bad); assert r.returncode == 1 and "0000609" in r.stdout

def test_quality_outside_the_quality_block_is_reported(tmp_path):
    r = run(tmp_path, GOOD.replace("tasteo:0000602 tasteo:0000111", "tasteo:0000602 tasteo:0000241"))
    assert r.returncode == 1 and "0000602" in r.stdout

def test_potency_value_without_type_is_reported(tmp_path):
    r = run(tmp_path, GOOD.replace('tasteo:0000612 "pEC50" ;', ''))
    assert r.returncode == 1 and "potency" in r.stdout.lower()

def test_shipped_graphs_conform():
    r = subprocess.run([sys.executable, "scripts/shacl_check.py"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-3000:]


# --- group result claims (Perception-evidence KG) ---
GROUP = PREFIX + """ex:t1 a tasteo:0000437 ; tasteo:0000614 ex:g1 ; tasteo:0000615 ex:s1 ; tasteo:0000616 "0.579"^^xsd:decimal ; tasteo:0000617 "mean" ;
  tasteo:0000618 "0.10"^^xsd:decimal ; tasteo:0000619 "SE" ; tasteo:0000620 "mM" ; tasteo:0000622 "Table 2" ; tasteo:0000628 "detection" ;
  tasteo:0000601 <http://purl.obolibrary.org/obo/CHEBI_8502> ; tasteo:0000602 tasteo:0000114 ;
  tasteo:0000093 "PMID:15547448" ; tasteo:0000094 tasteo:0000241 ; prov:wasDerivedFrom <https://identifiers.org/pubmed:15547448> ; prov:wasAttributedTo <https://orcid.org/0000-0000-0000-0000> .
ex:d1 a tasteo:0000439 ; tasteo:0000614 ex:g1 ; tasteo:0000615 ex:s1 ; tasteo:0000616 "17"^^xsd:decimal ; tasteo:0000617 "count" ; tasteo:0000620 "participants" ;
  tasteo:0000622 "Table 1" ; tasteo:0000627 tasteo:0000012 ;
  tasteo:0000093 "PMID:15547448" ; tasteo:0000094 tasteo:0000241 ; prov:wasDerivedFrom <https://identifiers.org/pubmed:15547448> ; prov:wasAttributedTo <https://orcid.org/0000-0000-0000-0000> .
"""

def test_well_formed_group_results_conform(tmp_path):
    r = run(tmp_path, GROUP); assert r.returncode == 0, r.stdout + r.stderr

def test_group_result_without_locator_or_unit_violates(tmp_path):
    r = run(tmp_path, GROUP.replace('tasteo:0000622 "Table 2" ; ', ''))
    assert r.returncode == 1 and "0000622" in r.stdout
    r = run(tmp_path, GROUP.replace('tasteo:0000620 "mM" ; ', ''))
    assert r.returncode == 1 and "0000620" in r.stdout
    r = run(tmp_path, GROUP.replace('"0.579"^^xsd:decimal', '"about 0.6"'))
    assert r.returncode == 1 and "0000616" in r.stdout

def test_dispersion_value_and_type_must_occur_together(tmp_path):
    r = run(tmp_path, GROUP.replace('tasteo:0000619 "SE" ; ', ''))
    assert r.returncode == 1 and "dispersion value and dispersion type must occur together" in r.stdout
    r = run(tmp_path, GROUP.replace('tasteo:0000618 "0.10"^^xsd:decimal ; ', ''))
    assert r.returncode == 1 and "dispersion value and dispersion type must occur together" in r.stdout

def test_threshold_claim_needs_kind_compound_and_quality(tmp_path):
    for gone, name in (('tasteo:0000628 "detection" ;', "0000628"), ('tasteo:0000601 <http://purl.obolibrary.org/obo/CHEBI_8502> ; ', "0000601"), ('tasteo:0000602 tasteo:0000114 ;', "0000602")):
        assert gone in GROUP
        r = run(tmp_path, GROUP.replace(gone, '')); assert r.returncode == 1 and name in r.stdout, name
    r = run(tmp_path, GROUP.replace('"detection"', '"absolute"')); assert r.returncode == 1 and "0000628" in r.stdout

def test_distribution_claim_needs_a_status(tmp_path):
    r = run(tmp_path, GROUP.replace('tasteo:0000627 tasteo:0000012 ;', ''))
    assert r.returncode == 1 and "0000627" in r.stdout


def test_tasting_report_cannot_describe_another_events_experience(tmp_path):
    graph = rdflib.Graph().parse(ROOT / "data/rdf/example.ttl")
    hto = rdflib.Namespace(TasteO)
    sulo = rdflib.Namespace("https://w3id.org/sulo/")
    experiences = sorted(graph.subjects(rdflib.RDF.type, hto["0000040"]))
    report = next(graph.subjects(sulo.refersTo, experiences[0]))
    graph.remove((report, sulo.refersTo, experiences[0]))
    graph.add((report, sulo.refersTo, experiences[1]))
    result = run(tmp_path, graph.serialize(format="turtle"))
    assert result.returncode == 1
    assert "must describe the experience of the tasting event that preceded reporting" in result.stdout


def test_unknown_taste_descriptor_is_rejected(tmp_path):
    graph = rdflib.Graph().parse(ROOT / "data/rdf/example.ttl")
    hto = rdflib.Namespace(TasteO)
    sulo = rdflib.Namespace("https://w3id.org/sulo/")
    report = next(graph.subjects(sulo.refersTo, hto["0000114"]))
    graph.remove((report, sulo.refersTo, hto["0000114"]))
    graph.add((report, sulo.refersTo, hto["0000199"]))
    result = run(tmp_path, graph.serialize(format="turtle"))
    assert result.returncode == 1
    assert "must refer to one declared taste descriptor" in result.stdout


def test_tasting_event_requires_exactly_one_reporting_event(tmp_path):
    graph = rdflib.Graph().parse(ROOT / "data/rdf/example.ttl")
    sulo = rdflib.Namespace("https://w3id.org/sulo/")
    (first, _), (_, other), *_ = sorted(graph.subject_objects(sulo.precedes))
    graph.add((first, sulo.precedes, other))
    result = run(tmp_path, graph.serialize(format="turtle"))
    assert result.returncode == 1
    assert "must precede exactly one taste reporting event" in result.stdout


def test_same_descriptor_cannot_be_reported_twice_for_one_tasting(tmp_path):
    graph = rdflib.Graph().parse(ROOT / "data/rdf/example.ttl")
    hto = rdflib.Namespace(TasteO)
    sulo = rdflib.Namespace("https://w3id.org/sulo/")
    report = sorted(graph.subjects(sulo.refersTo, hto["0000114"]))[0]
    reporting = next(graph.subjects(sulo.hasParticipant, report))
    copy = rdflib.URIRef(str(report) + "-copy")
    for predicate, obj in list(graph.predicate_objects(report)):
        graph.add((copy, predicate, obj))
    graph.add((reporting, sulo.hasParticipant, copy))
    result = run(tmp_path, graph.serialize(format="turtle"))
    assert result.returncode == 1
    assert "must not hold two reports of the same taste descriptor" in result.stdout


def test_reported_prop_status_must_be_a_prop_status_class(tmp_path):
    graph = rdflib.Graph().parse(ROOT / "data/rdf/example.ttl")
    hto = rdflib.Namespace(TasteO)
    sulo = rdflib.Namespace("https://w3id.org/sulo/")
    datum = sorted(graph.subjects(rdflib.RDF.type, hto["0000045"]))[0]
    graph.remove((datum, sulo.hasValue, None))
    graph.add((datum, sulo.hasValue, rdflib.Literal(str(hto["0000114"]), datatype=rdflib.XSD.anyURI)))
    result = run(tmp_path, graph.serialize(format="turtle"))
    assert result.returncode == 1
    assert "must be one of the three PROP status classes" in result.stdout



def test_duplicate_report_is_caught_when_the_descriptor_is_typed_through_a_subclass(tmp_path):
    """The report shape accepts a descriptor typed by a subclass of taste descriptor
    code, so the duplicate rule must follow the subclass too. The copy is a blank
    node: report identity must not depend on comparing IRIs as strings."""
    graph = rdflib.Graph().parse(ROOT / "data/rdf/example.ttl")
    hto = rdflib.Namespace(TasteO)
    sulo = rdflib.Namespace("https://w3id.org/sulo/")
    ex = rdflib.Namespace("https://example.org/")
    graph.add((ex.LocalDescriptorCode, rdflib.RDFS.subClassOf, hto["0000044"]))
    graph.add((ex.localBitterness, rdflib.RDF.type, ex.LocalDescriptorCode))
    graph.add((ex.localBitterness, rdflib.RDFS.subClassOf, hto["0000114"]))
    report = sorted(graph.subjects(sulo.refersTo, hto["0000114"]))[0]
    reporting = next(graph.subjects(sulo.hasParticipant, report))
    graph.remove((report, sulo.refersTo, hto["0000114"]))
    graph.add((report, sulo.refersTo, ex.localBitterness))
    copy = rdflib.BNode()
    for predicate, obj in list(graph.predicate_objects(report)):
        graph.add((copy, predicate, obj))
    graph.add((reporting, sulo.hasParticipant, copy))
    result = run(tmp_path, graph.serialize(format="turtle"))
    assert result.returncode == 1
    assert "must not hold two reports of the same taste descriptor" in result.stdout
