"""Receptor layer: grouping classes, imported HGNC genes, quality->receptor axioms."""
import csv, pathlib, re
import rdflib
from rdflib.namespace import OWL, RDF, RDFS

ROOT = pathlib.Path(__file__).resolve().parent.parent
TasteO = "https://w3id.org/tasteo/TASTEO_"
HGNC = "https://identifiers.org/hgnc/"
DEF_SOURCE = rdflib.URIRef("http://purl.obolibrary.org/obo/IAO_0000119")

TAS2R = {9584, 14909, 14910, 14911, 14912, 14913, 14915, 14917, 14918, 14919, 14920,
         14921, 19108, 19109, 19112, 19113, 18886, 18885, 18883, 18888, 18875, 18876,
         18877, 18882, 20639}          # the 25 functional human TAS2R genes
OTHER = {14448, 14905, 15661,          # TAS1R1/2/3
         19656,                         # OTOP1
         10599, 10600, 10602,           # SCNN1A/B/G
         1514, 1663, 19061,             # CASR, CD36, FFAR4
         12716, 497, 17961, 1375}       # TRPV1, TRPA1, TRPM8, CA4

def graph():
    g = rdflib.Graph(); g.parse(ROOT / "tasteo.owl", format="xml"); return g

def test_grouping_classes_exist_with_labels():
    g = graph()
    for local, label in {"0000500": "taste receptor gene",
                         "0000501": "bitter taste receptor gene",
                         "0000502": "sweet and umami taste receptor gene",
                         "0000503": "sour taste receptor gene",
                         "0000504": "salt taste receptor gene",
                         "0000505": "candidate taste receptor gene",
                         "0000506": "chemesthetic sensor gene"}.items():
        assert (rdflib.URIRef(TasteO + local), RDFS.label, rdflib.Literal(label)) in g, local

def test_every_receptor_gene_is_imported_and_parented():
    g = graph()
    for hid in TAS2R | OTHER:
        gene = rdflib.URIRef(HGNC + str(hid))
        assert (gene, RDFS.label, None) in g, f"HGNC:{hid} not imported"
        parents = set(g.objects(gene, RDFS.subClassOf))
        assert any(str(p).startswith(TasteO + "00005") for p in parents), f"HGNC:{hid} not grouped"
    for hid in TAS2R:
        assert (rdflib.URIRef(HGNC + str(hid)), RDFS.subClassOf, rdflib.URIRef(TasteO + "0000501")) in g

def detected_by(g):
    found = {}
    for q, r in g.subject_objects(RDFS.subClassOf):
        if (r, OWL.onProperty, rdflib.URIRef(TasteO + "0000062")) in g:
            for v in g.objects(r, OWL.someValuesFrom):
                found.setdefault(str(q), set()).add(str(v))
    return found

def test_basic_tastes_name_their_receptors():
    found = detected_by(graph())
    assert found[TasteO + "0000111"] == {HGNC + "14905", HGNC + "15661"}      # sweetness: TAS1R2, TAS1R3
    assert found[TasteO + "0000115"] == {HGNC + "14448", HGNC + "15661"}      # umami: TAS1R1, TAS1R3
    assert found[TasteO + "0000112"] == {HGNC + "19656"}                      # sourness: OTOP1
    assert found[TasteO + "0000114"] == {TasteO + "0000501"}                     # bitterness: the TAS2R family
    assert found[TasteO + "0000131"] == {HGNC + "9584"}                       # thiourea bitterness: TAS2R38

def test_every_receptor_axiom_cites_a_pmid_in_the_verified_list():
    """Review focus 1. The TSV is the source of truth for citations; every row
    must carry a PMID, and that PMID must appear in docs/verified-citations.tsv,
    which only `scripts/verify_citations.py --record` writes."""
    verified = {r["pmid"] for r in csv.DictReader(
        open(ROOT / "docs" / "verified-citations.tsv"), delimiter="\t")}
    rows = list(csv.DictReader(open(ROOT / "src" / "templates" / "receptor_axioms.tsv"),
                               delimiter="\t"))[1:]
    assert rows
    for row in rows:
        m = re.fullmatch(r"PMID:(\d+)", row["citation"].strip())
        assert m, f"{row['ID']} -> {row['receptor']}: citation {row['citation']!r} is not a PMID"
        assert m.group(1) in verified, f"PMID:{m.group(1)} is not in docs/verified-citations.tsv"


def test_detected_by_receptor_is_defined_over_genes():
    g = graph()
    definition = str(next(g.objects(rdflib.URIRef(TasteO + "0000062"),
                                    rdflib.URIRef("http://purl.obolibrary.org/obo/IAO_0000115"))))
    assert "gene" in definition, definition
