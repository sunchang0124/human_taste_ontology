"""Shared pieces for every TasteO converter: namespaces, CURIE resolution, the
comment-aware sheet reader, and the one function that writes provenance so
every reified claim carries it the same way."""
from __future__ import annotations
import csv, pathlib, re
from rdflib import Graph, Literal, Namespace, URIRef

ROOT = pathlib.Path(__file__).resolve().parent.parent
OBO = Namespace("http://purl.obolibrary.org/obo/")
HTO_NS = "https://w3id.org/tasteo/TASTEO_"
EX = Namespace("https://w3id.org/tasteo/data/")
SULO = Namespace("https://w3id.org/sulo/")
PROV = Namespace("http://www.w3.org/ns/prov#")
DCTERMS = Namespace("http://purl.org/dc/terms/")
IDENTIFIERS = "https://identifiers.org/"

EVIDENCE = {"literature": "0000241", "panel data": "0000242",
            "expert assertion": "0000243", "personal tasting": "0000244",
            "database record": "0000245"}
PMID_RE = re.compile(r"^PMID:(\d+)$")
DOI_RE = re.compile(r"^doi:(10\.\d{4,9}/\S+)$", re.IGNORECASE)


def hto(local: str) -> URIRef:
    return URIRef(HTO_NS + local)


def curie_to_iri(curie: str) -> URIRef:
    prefix, local = curie.strip().split(":", 1)
    if prefix.upper() == "HGNC":
        return URIRef(f"{IDENTIFIERS}hgnc/{local}")
    if prefix.upper() == "TASTEO":
        return URIRef(HTO_NS + local)
    return OBO[f"{prefix}_{local}"]


def source_iri(source: str) -> URIRef | None:
    m = PMID_RE.match(source.strip())
    if m:
        return URIRef(f"{IDENTIFIERS}pubmed:{m.group(1)}")
    m = DOI_RE.match(source.strip())
    if m:
        return URIRef(f"https://doi.org/{m.group(1)}")
    return None


def load_curator() -> URIRef | None:
    path = ROOT / "src" / "curators.tsv"
    if not path.exists():
        return None
    rows = list(csv.DictReader(open(path), delimiter="\t"))
    return URIRef(f"https://orcid.org/{rows[0]['orcid']}") if rows else None


def add_provenance(g: Graph, node: URIRef, source: str, evidence_local: str,
                   curator: URIRef | None, claim: bool = True) -> None:
    """Write provenance on `node`. `claim=True` (the default) also writes the
    two TasteO claim properties, whose domain is TASTEO:0000440 taste claim; pass
    `claim=False` for nodes that are not claims (a cohort group, a threshold
    datum) so the reasoner is not told they are."""
    if claim:
        g.add((node, hto("0000093"), Literal(source)))
        g.add((node, hto("0000094"), hto(evidence_local)))
    iri = source_iri(source)
    if iri is not None:
        g.add((node, PROV.wasDerivedFrom, iri))
        g.add((node, DCTERMS.source, iri))
    if curator is not None:
        g.add((node, PROV.wasAttributedTo, curator))


def bind_all(g: Graph) -> None:
    g.bind("obo", OBO); g.bind("ex", EX); g.bind("prov", PROV); g.bind("dcterms", DCTERMS)


class _CommentStrippingReader:
    """Feed csv.DictReader while remembering where each record really began,
    so error messages name the physical line a person sees in their editor."""

    def __init__(self, handle):
        self._handle = handle
        self._pending: list[int] = []

    def __iter__(self):
        for number, line in enumerate(self._handle, start=1):
            if line.lstrip().startswith("#"):
                continue
            if not line.strip("\r\n"):       # csv skips empty lines, so they must not be counted as records
                continue
            self._pending.append(number)
            yield line

    def take(self) -> int:
        number = self._pending[0] if self._pending else 0
        self._pending.clear()
        return number


def sheet_rows(handle):
    """Return (fieldnames, iterator of (physical line number, row dict))."""
    tracker = _CommentStrippingReader(handle)
    reader = csv.DictReader(tracker)
    fieldnames = list(reader.fieldnames or ())
    tracker.take()

    def rows():
        for row in reader:
            yield tracker.take(), row

    return fieldnames, rows()


def template_rows(name: str) -> list[dict]:
    path = ROOT / "src" / "templates" / name
    if not path.exists():
        return []
    with open(path) as fh:
        return list(csv.DictReader(fh, delimiter="\t"))[1:]
