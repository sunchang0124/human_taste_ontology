#!/usr/bin/env python3
"""Convert a tasting sheet CSV into RDF instance data typed by TasteO.

Every rated quality becomes one TASTEO:0000005 taste percept assertion so that a
single person's single perception of a single sample is addressable.

Two collected columns are deliberately not emitted. `age_band` is a
quasi-identifier that adds nothing to any competency question, and `notes` is
unstructured free text with no TasteO property that would carry it honestly; both
stay in the CSV and neither reaches the RDF.
"""
from __future__ import annotations
import argparse, csv, pathlib, sys
from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD

OBO = Namespace("http://purl.obolibrary.org/obo/")
EX = Namespace("https://w3id.org/tasteo/data/")
HTO_NS = "https://w3id.org/tasteo/TASTEO_"
TasteO = {n: URIRef(HTO_NS + n) for n in (
    "0000001", "0000003", "0000005", "0000006", "0000007", "0000011", "0000012",
    "0000013", "0000014", "0000017", "0000021", "0000022", "0000023", "0000050",
    "0000051", "0000052", "0000053", "0000054", "0000055", "0000056", "0000057",
    "0000059", "0000063", "0000070", "0000073", "0000076", "0000152", "0000300",
    "0000302")}

QUALITY_COLUMNS = {
    "sweetness":   URIRef(HTO_NS + "0000111"),
    "sourness":    URIRef(HTO_NS + "0000112"),
    "bitterness":  URIRef(HTO_NS + "0000114"),
    "astringency": URIRef(HTO_NS + "0000141"),
}
PROP_STATUS = {"none": TasteO["0000012"], "medium": TasteO["0000013"], "strong": TasteO["0000014"]}

# Columns without which the sheet cannot be converted correctly. `consent` is
# the critical one: if it is missing or misspelled, every row silently fails
# the consent test and the converter writes an empty graph and exits 0, which
# reads as success and is in fact a silent consent bypass.
REQUIRED_COLUMNS = ("participant_id", "consent", "sample_id", "sample_order",
                    "minutes_since_opening", "sweetness", "sourness",
                    "bitterness", "astringency", "liking")


class SheetError(Exception):
    pass


def default_samples_path(csv_path: pathlib.Path) -> pathlib.Path:
    """The sample manifest that sits beside a tasting sheet.

    `..._tasting.csv` pairs with `..._samples.csv`; anything else pairs with
    `samples.csv` in the same directory. The manifest is optional.
    """
    if "_tasting" in csv_path.name:
        return csv_path.with_name(csv_path.name.replace("_tasting", "_samples"))
    return csv_path.with_name("samples.csv")


def load_samples(path: pathlib.Path) -> dict:
    """Read sample_id -> (FoodOn IRI, label) from an optional sample manifest.

    Without this, a sample node is an opaque URI that nothing in the wider
    ontology ecosystem can be joined against; with it, cq01 can group perceived
    qualities by the FoodOn food class actually tasted.
    """
    samples: dict = {}
    if not path.exists():
        return samples
    with open(path) as fh:
        for row in csv.DictReader(l for l in fh if not l.lstrip().startswith("#")):
            curie = (row.get("foodon_id") or "").strip()
            sid = (row.get("sample_id") or "").strip()
            if not sid or not curie:
                continue
            if ":" not in curie:
                raise SheetError(f"sample {sid}: foodon_id {curie!r} is not a CURIE")
            prefix, local = curie.split(":", 1)
            samples[sid] = (URIRef(HTO_NS + local) if prefix == "TASTEO" else OBO[f"{prefix}_{local}"], (row.get("label") or "").strip())
    return samples


def check_range(row: dict, col: str, lo: float, hi: float) -> float:
    raw = (row.get(col) or "").strip()
    try:
        val = float(raw)
    except ValueError as exc:
        raise SheetError(f"row {row['participant_id']}/{row['sample_id']}: "
                         f"{col} is {raw!r}, expected a number") from exc
    if not lo <= val <= hi:
        raise SheetError(f"row {row['participant_id']}/{row['sample_id']}: "
                         f"{col} is {val:g}, outside the permitted range {lo:g}-{hi:g}")
    return val


def convert(csv_path: pathlib.Path, out_path: pathlib.Path, session_id: str,
            samples_path: pathlib.Path | None = None) -> int:
    samples = load_samples(samples_path or default_samples_path(csv_path))
    g = Graph()
    g.bind("hto", OBO)
    g.bind("ex", EX)
    session = EX[f"session/{session_id}"]
    g.add((session, RDF.type, TasteO["0000017"]))

    written = 0
    with open(csv_path) as fh:
        reader = csv.DictReader(l for l in fh if not l.lstrip().startswith("#"))
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or ())]
        if missing:
            raise SheetError(f"{csv_path}: missing required column(s): "
                             f"{', '.join(missing)}")

        seen: set = set()
        for row in reader:
            pid, sid = row["participant_id"].strip(), row["sample_id"].strip()
            # One participant tastes one sample once. Two rows for the same
            # pair would otherwise merge into a single event node carrying two
            # conflicting values for every rating.
            if (pid, sid) in seen:
                raise SheetError(f"duplicate row for participant {pid}, "
                                 f"sample {sid}: each participant may appear "
                                 f"once per sample")
            seen.add((pid, sid))

            if (row.get("consent") or "").strip().lower() != "yes":
                continue
            person = EX[f"participant/{session_id}/{pid}"]
            event = EX[f"event/{session_id}/{pid}/{sid}"]
            sample = EX[f"sample/{session_id}/{sid}"]

            g.add((event, RDF.type, TasteO["0000001"]))
            g.add((sample, RDF.type, TasteO["0000003"]))
            food = samples.get(sid)
            if food is not None:
                g.add((sample, TasteO["0000059"], food[0]))
                if food[1]:
                    g.add((sample, RDFS.label, Literal(food[1])))
            g.add((event, TasteO["0000050"], person))
            g.add((event, TasteO["0000051"], sample))
            g.add((event, TasteO["0000056"], session))
            g.add((event, TasteO["0000073"],
                   Literal(int(check_range(row, "sample_order", 1, 99)), datatype=XSD.integer)))
            g.add((event, TasteO["0000076"],
                   Literal(check_range(row, "minutes_since_opening", 0, 10000), datatype=XSD.decimal)))

            status = PROP_STATUS.get((row.get("prop_strip") or "").strip().lower())
            if status is not None:
                g.add((person, TasteO["0000057"], status))
            if (row.get("current_smoker") or "").strip().lower() == "yes":
                g.add((person, RDF.type, TasteO["0000022"]))
            if (row.get("recent_smell_loss") or "").strip().lower() == "yes":
                g.add((person, RDF.type, TasteO["0000023"]))

            for col, quality in QUALITY_COLUMNS.items():
                value = check_range(row, col, 0, 100)
                assertion = EX[f"assertion/{session_id}/{pid}/{sid}/{col}"]
                rating = EX[f"rating/{session_id}/{pid}/{sid}/{col}"]
                g.add((assertion, RDF.type, TasteO["0000005"]))
                g.add((assertion, TasteO["0000052"], quality))
                g.add((assertion, TasteO["0000053"], rating))
                g.add((rating, RDF.type, TasteO["0000006"]))
                g.add((rating, TasteO["0000070"], Literal(value, datatype=XSD.decimal)))
                g.add((rating, TasteO["0000054"], TasteO["0000300"]))
                g.add((event, TasteO["0000063"], assertion))
                written += 1

            # Aftertaste is collected as a yes/no presence, not a magnitude,
            # so it gets a percept assertion with no intensity rating hung off
            # it. Emitting it with a rating would invent a number nobody gave.
            if (row.get("aftertaste_present") or "").strip().lower() == "yes":
                assertion = EX[f"assertion/{session_id}/{pid}/{sid}/aftertaste"]
                g.add((assertion, RDF.type, TasteO["0000005"]))
                g.add((assertion, TasteO["0000052"], TasteO["0000152"]))
                g.add((event, TasteO["0000063"], assertion))
                written += 1

            liking = EX[f"liking/{session_id}/{pid}/{sid}"]
            g.add((liking, RDF.type, TasteO["0000007"]))
            g.add((liking, TasteO["0000070"],
                   Literal(check_range(row, "liking", 1, 9), datatype=XSD.decimal)))
            g.add((liking, TasteO["0000054"], TasteO["0000302"]))
            g.add((event, TasteO["0000055"], liking))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=out_path, format="turtle")
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv_path", type=pathlib.Path)
    ap.add_argument("out_path", type=pathlib.Path)
    ap.add_argument("--session", required=True)
    ap.add_argument("--samples", type=pathlib.Path, default=None,
                    help="sample manifest mapping sample_id to a FoodOn class; "
                         "defaults to the *_samples.csv beside the tasting sheet")
    args = ap.parse_args()
    try:
        n = convert(args.csv_path, args.out_path, args.session, args.samples)
    except SheetError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {args.out_path}: {n} percept assertions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
