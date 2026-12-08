"""The taste-profile layer's ontology terms: properties, vocabularies, interactions."""
import pathlib
import rdflib
from rdflib.namespace import OWL, RDF, RDFS

ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"


def graph():
    g = rdflib.Graph()
    g.parse(ROOT / "tasteo.owl", format="xml")
    return g


def term(local):
    return rdflib.URIRef(TasteO + local)


def curie_iri(curie):
    """Resolve a CURIE to its full IRI: TasteO terms under https://w3id.org/tasteo/,
    imported OBO terms under the OBO PURL base."""
    prefix, local = curie.split(":", 1)
    if prefix == "TASTEO":
        return rdflib.URIRef(f"https://w3id.org/tasteo/TASTEO_{local}")
    if prefix == "xsd":
        return rdflib.URIRef(f"http://www.w3.org/2001/XMLSchema#{local}")
    return rdflib.URIRef(f"http://purl.obolibrary.org/obo/{prefix}_{local}")


# (label, owl_type, domain CURIE or None, range CURIE or None). Domain/range
# taken verbatim from Task 1 brief Step 4's table, including the deliberately
# empty cells (TASTEO:0000080/0000086 domains; TASTEO:0000092/0000095 domain+range).
NEW_PROPERTIES = {
    "0000080": ("has profile entry", OWL.ObjectProperty, None, "TASTEO:0000400"),
    "0000081": ("entry quality", OWL.ObjectProperty, "TASTEO:0000400", "TASTEO:0000100"),
    "0000082": ("entry level", OWL.ObjectProperty, "TASTEO:0000440", "TASTEO:0000200"),
    "0000083": ("entry phase", OWL.ObjectProperty, "TASTEO:0000400", "TASTEO:0000210"),
    "0000084": ("holds for group", OWL.ObjectProperty, "TASTEO:0000400", "TASTEO:0000220"),
    "0000085": ("obsolete elicited by tastant", OWL.ObjectProperty, None, None),
    "0000086": ("contains tastant", OWL.ObjectProperty, None, "CHEBI:24431"),
    "0000087": ("interaction agent", OWL.ObjectProperty, "TASTEO:0000410", "TASTEO:0000100"),
    "0000088": ("interaction target", OWL.ObjectProperty, "TASTEO:0000410", "TASTEO:0000100"),
    "0000089": ("obsolete interaction effect", OWL.ObjectProperty, None, None),
    "0000090": ("demonstrated with", OWL.ObjectProperty, "TASTEO:0000410", "CHEBI:24431"),
    "0000091": ("explained by interaction", OWL.ObjectProperty, "TASTEO:0000400", "TASTEO:0000410"),
    "0000092": ("level rank", OWL.AnnotationProperty, None, None),
    # NOTE: ROBOT's template keyword for a data property is `owl:DataProperty`
    # (see properties.tsv's TYPE column); OWL serialises it as
    # `owl:DatatypeProperty`, which is what rdflib reads back here. Writing
    # `owl:DatatypeProperty` in the template itself is a different, silent
    # bug: ROBOT does not recognise it as a keyword and instead CURIE-resolves
    # it, declaring the subject a named individual of it - illegal
    # property/individual punning that also drops the term from tasteo.obo.
    "0000093": ("source statement", OWL.DatatypeProperty, "TASTEO:0000440", "xsd:string"),
    "0000094": ("has evidence type", OWL.ObjectProperty, "TASTEO:0000440", "TASTEO:0000240"),
    "0000095": ("interaction condition", OWL.AnnotationProperty, None, None),
    "0000096": ("group defined by status", OWL.AnnotationProperty, None, None),
    "0000097": ("group defined by diplotype", OWL.ObjectProperty, "TASTEO:0000222", "TASTEO:0000015"),
}


def test_every_new_property_is_declared_with_the_right_type_and_label():
    g = graph()
    for local, (label, owl_type, _domain, _range) in NEW_PROPERTIES.items():
        subject = term(local)
        assert (subject, RDF.type, owl_type) in g, f"{local} {label}: wrong or missing type"
        assert (subject, RDFS.label, rdflib.Literal(label)) in g, f"{local}: label mismatch"


def test_every_new_property_has_the_expected_domain_and_range():
    """A property whose keyword ROBOT does not recognise silently loses its
    domain/range (see TASTEO:0000093's history) rather than failing the build,
    so type-checking alone is not enough."""
    g = graph()
    for local, (label, _owl_type, domain, range_) in NEW_PROPERTIES.items():
        subject = term(local)
        domains = set(g.objects(subject, RDFS.domain))
        ranges = set(g.objects(subject, RDFS.range))
        expected_domains = {curie_iri(domain)} if domain else set()
        expected_ranges = {curie_iri(range_)} if range_ else set()
        assert domains == expected_domains, (
            f"{local} {label}: domain {sorted(domains)}, expected {sorted(expected_domains)}"
        )
        assert ranges == expected_ranges, (
            f"{local} {label}: range {sorted(ranges)}, expected {sorted(expected_ranges)}"
        )


def test_every_new_property_carries_exactly_its_intended_type():
    """Scoped to the 18 new properties only: the TASTEO:0000015 / TASTEO:0000012-14
    class/individual punning sanctioned by ruling R3 is a different,
    deliberate case and must not be flagged here."""
    g = graph()
    for local, (label, owl_type, _domain, _range) in NEW_PROPERTIES.items():
        types = set(g.objects(term(local), RDF.type))
        assert types == {owl_type}, f"{local} {label}: types {sorted(types)}, expected only {owl_type}"


def test_every_new_property_carries_a_definition():
    """missing_definition is an ERROR in src/report_profile.txt, so a property
    without IAO:0000115 fails the build, not just this test."""
    g = graph()
    definition = rdflib.URIRef("http://purl.obolibrary.org/obo/IAO_0000115")
    for local in NEW_PROPERTIES:
        assert (term(local), definition, None) in g, f"{local} has no definition"


def test_chemical_entity_is_imported():
    g = graph()
    assert (rdflib.URIRef("http://purl.obolibrary.org/obo/CHEBI_24431"), RDFS.label, None) in g


VOCABULARY = {
    "0000200": ["0000201", "0000202", "0000203", "0000204", "0000205"],
    "0000210": ["0000211", "0000212", "0000213", "0000214"],
    "0000240": ["0000241", "0000242", "0000243", "0000244", "0000245"],
}
RANKS = {"0000201": 0, "0000202": 1, "0000203": 2, "0000204": 3, "0000205": 4}


def test_slot_vocabularies_contain_exactly_the_enumerated_members():
    """Closed lists. A member appearing that the converter does not know about
    would be accepted by the ontology and rejected by the sheet, silently."""
    g = graph()
    for parent, members in VOCABULARY.items():
        found = {str(s).replace(TasteO, "") for s in g.subjects(RDF.type, term(parent))}
        assert found == set(members), f"{parent}: expected {members}, found {sorted(found)}"


def test_intensity_levels_are_ranked_zero_to_four():
    g = graph()
    rank = term("0000092")
    for local, expected in RANKS.items():
        values = [int(o) for o in g.objects(term(local), rank)]
        assert values == [expected], f"{local}: rank {values}, expected [{expected}]"


def test_taster_groups_point_back_at_the_v1_core():
    """A group is not a new parallel vocabulary: genotype groups name an
    TASTEO:0000015 diplotype, phenotype groups name an TASTEO:0000011 taster status."""
    g = graph()
    by_diplotype, by_status = term("0000097"), term("0000096")
    assert (term("0000224"), by_diplotype, None) in g
    assert (term("0000226"), by_diplotype, None) in g
    assert (term("0000227"), by_status, term("0000012")) in g
    assert (term("0000229"), by_status, term("0000014")) in g


def test_the_two_reified_classes_exist():
    g = graph()
    for local in ("0000400", "0000410"):
        assert (term(local), RDF.type, OWL.Class) in g


ELICITATION = {
    "0000111": {"CHEBI_17992"},              # sweetness      <- sucrose
    "0000112": {"CHEBI_30769"},              # sourness       <- citric acid
    "0000113": {"CHEBI_26710"},              # saltiness      <- sodium chloride
    "0000115": {"CHEBI_16015"},              # umami          <- L-glutamic acid
    "0000131": {"CHEBI_8502", "CHEBI_46261"},  # thiourea bitterness  <- PROP, PTC
    "0000132": {"CHEBI_16226"},              # limonoid bitterness  <- limonin
    "0000133": {"CHEBI_28819"},              # flavanone bitterness <- naringin
    "0000134": {"CHEBI_27732"},              # alkaloid bitterness  <- caffeine
}


def test_qualities_identify_reference_stimuli():
    """CQ13 uses reference stimuli to suggest candidate tasting observations."""
    g = graph()
    property_iri = term("0000078")
    assert (property_iri, RDF.type, OWL.AnnotationProperty) in g
    for quality, chebis in ELICITATION.items():
        expected = {rdflib.URIRef("http://purl.obolibrary.org/obo/" + chebi) for chebi in chebis}
        assert set(g.objects(term(quality), property_iri)) == expected
        assert not any((restriction, OWL.onProperty, term("0000085")) in g
                       for restriction in g.objects(term(quality), RDFS.subClassOf))


def test_the_two_precoordinated_temporal_terms_name_their_preferred_form():
    g = graph()
    for local in ("0000153", "0000154"):
        comments = " ".join(str(c) for c in g.objects(term(local), RDFS.comment))
        assert "finish" in comments.lower(), f"TASTEO:{local} does not name the preferred form"


import csv

INTERACTIONS_TSV = ROOT / "src" / "templates" / "interactions.tsv"


def interaction_rows():
    with open(INTERACTIONS_TSV) as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    return rows[1:]  # row 0 is ROBOT's template-string row


def test_at_least_one_interaction_rule_ships():
    assert interaction_rows(), "no interaction rules: the layer's contribution is empty"


def test_every_interaction_row_is_complete():
    """Each rule names its agent, target and effect class. Compound pairs and
    citations live on the observations (src/interactions/observations.tsv),
    checked by tests/test_interactions.py."""
    for row in interaction_rows():
        rule = row["ID"]
        for column in ("LABEL", "agent", "target", "effect"):
            assert (row.get(column) or "").strip(), f"{rule}: {column} is empty"
        assert row["effect"] in ("TASTEO:0000420", "TASTEO:0000421"), f"{rule}: bad effect"


def test_interaction_rules_reach_the_release_as_classes():
    g = graph()
    built = {s for s in g.subjects(RDFS.subClassOf, term("0000420"))} | \
            {s for s in g.subjects(RDFS.subClassOf, term("0000421"))}
    assert len(built) == len(interaction_rows())


def test_obsolete_classes_with_one_successor_name_it():
    g = rdflib.Graph(); g.parse(pathlib.Path(__file__).resolve().parent.parent / "tasteo.owl")
    O = "http://purl.obolibrary.org/obo/"
    replaced = rdflib.URIRef(O + "IAO_0100001")
    for old, new in (("0000231", "0000420"), ("0000232", "0000421")):
        assert (rdflib.URIRef("https://w3id.org/tasteo/TASTEO_" + old), replaced, rdflib.URIRef("https://w3id.org/tasteo/TASTEO_" + new)) in g
    assert (replaced, RDF.type, OWL.AnnotationProperty) in g
    assert (replaced, RDFS.label, None) in g


def test_a_range_is_declared_where_the_type_holds_for_every_use():
    """The properties that received a range after 2.1.0. The ones left open on
    purpose are listed with their reason in docs/qa/oops/decisions.tsv."""
    g = graph()
    expected = {"0000062": "SO:0000704", "0000071": "xsd:decimal", "0000072": "xsd:decimal",
                "0000074": "xsd:boolean", "0000093": "xsd:string", "0000606": "xsd:decimal",
                "0000608": "xsd:string", "0000610": "xsd:string", "0000611": "xsd:decimal",
                "0000612": "xsd:string"}
    for local, range_ in expected.items():
        assert set(g.objects(term(local), RDFS.range)) == {curie_iri(range_)}, local
    assert not set(g.objects(term("0000075"), RDFS.range))  # xsd:date is outside the OWL 2 datatype map
