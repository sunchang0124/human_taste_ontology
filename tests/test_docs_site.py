"""The documentation site published from docs/ (GitHub Pages)."""
import pathlib, re
import rdflib
from rdflib.namespace import OWL, RDF, RDFS

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REPO = "https://github.com/sunchang0124/human_taste_ontology"


def test_widoco_index_names_every_hto_class():
    html = (DOCS / "widoco" / "index-en.html").read_text()
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl")
    missing = []
    for c in g.subjects(RDF.type, OWL.Class):
        if str(c).startswith("https://w3id.org/tasteo/HTO_"):
            if f'id="{str(c).rsplit("/", 1)[1]}"' not in html:
                missing.append(str(c))
            label = str(g.value(c, RDFS.label))
            assert label.replace("&", "&amp;") in html, label
    assert not missing, missing


def test_widoco_documents_the_current_version():
    html = (DOCS / "widoco" / "index-en.html").read_text()
    assert "https://w3id.org/tasteo/2026-12-01/hto.owl" in html


def test_landing_page_links_resolve_locally():
    html = (DOCS / "index.html").read_text()
    links = re.findall(r'href="([^"]+)"', html)
    assert len(links) >= 10
    for link in links:
        if link.startswith(REPO + "/blob/main/") or link.startswith(REPO + "/tree/main/"):
            path = ROOT / link.split("/main/", 1)[1]
        elif link.startswith("http") or link.startswith("#") or link.startswith("mailto:"):
            continue
        else:
            path = DOCS / link.split("#")[0]
        assert path.exists(), link
    for needle in ("widoco/index-en.html", "kg/README.md", "qa/metrics.md", "queries", "figures/schema.svg",
                   "https://w3id.org/tasteo/", "CC BY 4.0"):
        assert needle in html, needle
    assert (DOCS / ".nojekyll").exists()


def test_schema_svg_exists_and_names_group_result_claim():
    svg = (DOCS / "figures" / "schema.svg").read_text()
    assert svg.lstrip().startswith("<svg") or svg.lstrip().startswith("<?xml")
    rdflib.Graph()  # the figure is checked as text; it must name the classes it draws
    for needle in ("group result claim", "tastant taste claim", "receptor activation claim",
                   "published study report", "taste quality"):
        assert needle in svg, needle
    import xml.dom.minidom
    xml.dom.minidom.parseString(svg)


def test_schema_svg_labels_are_ontology_labels():
    svg = (DOCS / "figures" / "schema.svg").read_text()
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl")
    labels = {str(l) for l in g.objects(None, RDFS.label)}
    drawn = re.findall(r'data-term="([^"]+)"', svg)
    assert len(drawn) >= 8
    for d in drawn:
        assert d in labels, d


def test_every_edge_of_the_schema_figure_is_used_in_the_graphs_or_the_ontology():
    """Review finding I6: the figure drew 'group defined by diplotype', which no graph uses."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import schema_svg
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl")
    by_label = {str(l): s for s, l in g.subject_objects(RDFS.label)}
    kg = rdflib.Graph()
    for f in sorted((ROOT / "kg").glob("*.ttl")):
        kg.parse(f, format="turtle")
    for _src, _dst, label in schema_svg.EDGES:
        p = by_label[label]
        assert (None, p, None) in kg or (None, OWL.onProperty, p) in g, label
