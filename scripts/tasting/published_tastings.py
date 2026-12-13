#!/usr/bin/env python3
"""Convert two openly licensed, individual-level tasting datasets into tasting
records typed by TasteO.

yeomans2022  University of Sussex (CC BY 4.0): 236 adults rated the intensity of
             three NaCl and three PROP solutions on the gLMS; each has a PROP
             taster status. One tasting event per person and solution.
mennella2014 Monell (CC0 1.0): mothers and children; the first PROP
             concentration each could detect and the genotype at TAS2R38
             position 49 (rs713598). One threshold datum and one genotype
             assertion per person. A person who tasted none of the three
             concentrations as bitter gets a "threshold above tested range"
             datum; "didn't understand" and "not done" give no datum.

The source files are not committed. data/raw/tasting/SOURCES.tsv names where
each was fetched and its SHA-256; the converter refuses a file whose hash
differs. Columns that describe a person beyond what the tasting model needs
(age, BMI, sex, eating-behaviour scores, schooling, sibling grouping) are not
converted. The Monell paired comparisons with bitter blockers are out of scope.
"""
from __future__ import annotations
import argparse, csv, hashlib, pathlib, sys
from decimal import Decimal
from rdflib import Graph, Literal, RDF, RDFS, URIRef, XSD

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from hto_common import DCTERMS, EX, OBO, PROV, ROOT, SULO, curie_to_iri, hto  # noqa: E402

SOURCES = ROOT / "data" / "raw" / "tasting" / "SOURCES.tsv"
RAW = ROOT / "tmp" / "tasting"
PROP = OBO["CHEBI_8502"]
NACL = OBO["CHEBI_26710"]
TAS2R38 = curie_to_iri("HGNC:9584")
BITTERNESS = hto("0000114")
STATUS = {"NT": "0000012", "MT": "0000013", "ST": "0000014"}
# column -> (slug, compound, concentration, unit CURIE, unit slug, label)
YEOMANS_STIMULI = {
    "NaCl_1.0M": ("nacl-1000mM", NACL, "1000", "UO:0000063", "millimolar", "sodium chloride, 1.0 M aqueous solution"),
    "NaCl_0.1M": ("nacl-100mM", NACL, "100", "UO:0000063", "millimolar", "sodium chloride, 0.1 M aqueous solution"),
    "NaCl_0.01M": ("nacl-10mM", NACL, "10", "UO:0000063", "millimolar", "sodium chloride, 0.01 M aqueous solution"),
    "PROP_3.2mM": ("prop-3.2mM", PROP, "3.2", "UO:0000063", "millimolar", "6-n-propylthiouracil, 3.2 mM aqueous solution"),
    "PROP_0.32mM": ("prop-0.32mM", PROP, "0.32", "UO:0000063", "millimolar", "6-n-propylthiouracil, 0.32 mM aqueous solution"),
    "PROP_0.032mM": ("prop-0.032mM", PROP, "0.032", "UO:0000063", "millimolar", "6-n-propylthiouracil, 0.032 mM aqueous solution"),
}
MENNELLA_THRESHOLD = {"B (56MICRON)": "56", "B (56MICROM)": "56", "C(180MICRON)": "180", "D (560 MICRON)": "560"}
MENNELLA_HIGHEST = "560"
MENNELLA_GENOTYPE = {"A:A", "A:P", "P:P"}
LICENCE = {"CC BY 4.0": URIRef("https://creativecommons.org/licenses/by/4.0/"),
           "CC0 1.0": URIRef("https://creativecommons.org/publicdomain/zero/1.0/")}


class SourceError(Exception):
    pass


def sources() -> dict:
    return {r["key"]: r for r in csv.DictReader(open(SOURCES, newline=""), delimiter="\t")}


def checked_path(key: str) -> pathlib.Path:
    src = sources()[key]
    path = RAW / src["file"]
    if not path.exists():
        raise SourceError(f"{path} is missing; fetch it from {src['url']}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != src["sha256"]:
        raise SourceError(f"{path} has SHA-256 {digest}, expected {src['sha256']}")
    return path


def new_graph() -> Graph:
    g = Graph()
    for prefix, ns in (("tasteo", "https://w3id.org/tasteo/TASTEO_"), ("sulo", str(SULO)), ("obo", str(OBO)),
                       ("dcterms", str(DCTERMS)), ("prov", str(PROV))):
        g.bind(prefix, ns)
    return g


def describe(g: Graph, key: str, title: str) -> URIRef:
    src = sources()[key]
    ds = EX[f"dataset/tasting-{key}"]
    g.add((ds, RDF.type, PROV.Entity))
    g.add((ds, DCTERMS.title, Literal(title)))
    g.add((ds, DCTERMS.source, URIRef(f"https://doi.org/{src['dataset_doi']}")))
    g.add((ds, DCTERMS.isReferencedBy, URIRef(f"https://doi.org/{src['paper_doi']}")))
    g.add((ds, DCTERMS.license, LICENCE[src["licence"]]))
    g.add((ds, PROV.wasDerivedFrom, URIRef(f"https://doi.org/{src['dataset_doi']}")))
    return ds


def unit(g: Graph, curie: str, slug: str) -> URIRef:
    node = EX[f"unit/{slug}"]
    g.add((node, RDF.type, curie_to_iri(curie)))
    g.add((node, RDF.type, SULO.Unit))
    return node


def stimulus(g: Graph, key: str, slug: str, compound: URIRef, label: str) -> URIRef:
    node = EX[f"sample/{key}/{slug}"]
    g.add((node, RDF.type, hto("0000003")))
    g.add((node, RDFS.label, Literal(label)))
    g.add((node, hto("0000060"), compound))
    return node


def yeomans(path: pathlib.Path) -> Graph:
    key = "yeomans2022"
    g = new_graph()
    ds = describe(g, key, "Tasting records converted from Yeomans et al. (2022), University of Sussex")
    scale = EX[f"scale/{key}/glms"]
    g.add((scale, RDF.type, hto("0000300")))
    stim = {}
    for col, (slug, compound, conc, ucurie, uslug, label) in YEOMANS_STIMULI.items():
        s = stimulus(g, key, slug, compound, label)
        c = EX[f"data/{key}/{slug}/concentration"]
        g.add((c, RDF.type, hto("0000067")))
        g.add((c, SULO.refersTo, s))
        g.add((c, SULO.hasValue, Literal(Decimal(conc))))
        g.add((c, SULO.hasDirectPart, unit(g, ucurie, uslug)))
        stim[col] = (slug, s)
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))
    seen = set()
    for row in rows:
        pid = row["Participant ID"].strip()
        if not pid or pid in seen:
            raise SourceError(f"participant id missing or repeated: {pid!r}")
        seen.add(pid)
        person = EX[f"participant/{key}/{pid}"]
        session = EX[f"session/{key}/{pid}"]
        g.add((person, RDF.type, SULO.SpatialObject))
        g.add((person, PROV.wasDerivedFrom, ds))
        g.add((session, RDF.type, hto("0000017")))
        status = row["PROP_gLMS"].strip()
        if status not in STATUS:
            raise SourceError(f"participant {pid}: unknown PROP status {status!r}")
        sd = EX[f"data/{key}/{pid}/prop-status"]
        g.add((sd, RDF.type, hto("0000045")))
        g.add((sd, SULO.refersTo, person))
        g.add((sd, SULO.refersTo, session))
        g.add((sd, SULO.hasValue, Literal(str(hto(STATUS[status])), datatype=XSD.anyURI)))
        for col, (slug, s) in stim.items():
            value = Decimal(row[col])
            if not 0 <= value <= 100:
                raise SourceError(f"participant {pid}, {col}: {value} is outside the gLMS range")
            base = f"{key}/{pid}/{slug}"
            event, exp, rep = EX[f"event/{base}"], EX[f"experience/{base}"], EX[f"reporting/{base}"]
            taster, srole = EX[f"event/{base}/role/taster"], EX[f"event/{base}/role/stimulus"]
            assertion, rating = EX[f"assertion/{base}/intensity"], EX[f"rating/{base}/intensity"]
            g.add((session, SULO.hasDirectPart, event))
            g.add((session, SULO.hasDirectPart, rep))
            g.add((event, RDF.type, hto("0000001")))
            g.add((event, SULO.hasDirectPart, exp))
            g.add((exp, RDF.type, hto("0000040")))
            g.add((event, SULO.hasParticipant, taster))
            g.add((taster, RDF.type, hto("0000002")))
            g.add((taster, SULO.isFeatureOf, person))
            g.add((event, SULO.hasParticipant, srole))
            g.add((srole, RDF.type, hto("0000041")))
            g.add((srole, SULO.isFeatureOf, s))
            g.add((event, SULO.precedes, rep))
            g.add((rep, RDF.type, hto("0000042")))
            g.add((rep, SULO.hasParticipant, assertion))
            g.add((assertion, RDF.type, hto("0000005")))
            g.add((assertion, SULO.refersTo, exp))
            g.add((assertion, SULO.hasDirectPart, rating))
            g.add((rating, RDF.type, hto("0000006")))
            g.add((rating, SULO.hasValue, Literal(value)))
            g.add((rating, SULO.refersTo, scale))
    return g


def mennella(path: pathlib.Path) -> Graph:
    import openpyxl
    key = "mennella2014"
    g = new_graph()
    ds = describe(g, key, "Threshold and genotype records converted from Mennella et al. (2014), Monell Chemical Senses Center")
    series = stimulus(g, key, "prop-series", PROP,
                      "6-n-propylthiouracil, ascending aqueous series (56, 180 and 560 micromolar)")
    um = unit(g, "UO:0000064", "micromolar")
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h).strip() if h is not None else "" for h in rows[0]]
    col = {name: head.index(name) for name in ("MOMCHILD", "TAS2R38 rs713598")}
    first_day = next(i for i, h in enumerate(head) if h.startswith("PROPTHRESHOLD COPY OF FIRST DAY"))
    n = 0
    for r in rows[1:]:
        answer = r[first_day]
        if answer is None:        # the second test day of the same person
            continue
        n += 1
        sid = f"{n:03d}"
        person = EX[f"participant/{key}/{sid}"]
        kind = {"MOM": "mother", "CHILD": "child"}[str(r[col["MOMCHILD"]]).strip()]
        g.add((person, RDF.type, SULO.SpatialObject))
        g.add((person, RDFS.label, Literal(f"Mennella 2014 participant {sid} ({kind})")))
        g.add((person, PROV.wasDerivedFrom, ds))
        genotype = str(r[col["TAS2R38 rs713598"]]).strip()
        if genotype in MENNELLA_GENOTYPE:
            ga = EX[f"genotype/{key}/{sid}/tas2r38-49"]
            g.add((person, hto("0000058"), ga))
            g.add((ga, RDF.type, hto("0000068")))
            g.add((ga, SULO.refersTo, TAS2R38))
            g.add((ga, SULO.hasValue, Literal(genotype)))
        answer = str(answer).strip()
        conc = MENNELLA_THRESHOLD.get(answer)
        above = answer == "NONE TASTED BITTER"      # threshold above the strongest solution
        if conc or above:
            conc = conc or MENNELLA_HIGHEST
            t = EX[f"data/{key}/{sid}/prop-threshold"]
            g.add((t, RDF.type, hto("0000069" if above else "0000009")))
            g.add((t, SULO.refersTo, person))
            g.add((t, SULO.refersTo, series))
            g.add((t, hto("0000066"), BITTERNESS))
            g.add((t, SULO.hasValue, Literal(Decimal(conc))))
            g.add((t, SULO.hasDirectPart, um))
    return g


CONVERTERS = {"yeomans2022": yeomans, "mennella2014": mennella}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("key", choices=sorted(CONVERTERS))
    ap.add_argument("out", type=pathlib.Path)
    args = ap.parse_args()
    try:
        g = CONVERTERS[args.key](checked_path(args.key))
    except SourceError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    g.serialize(args.out, format="turtle")
    print(f"wrote {args.out} ({len(g)} triples)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
