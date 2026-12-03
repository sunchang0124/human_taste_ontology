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
from decimal import Decimal, InvalidOperation
from rdflib import Graph, Literal, RDF, RDFS, URIRef, XSD

from hto_common import EX, HTO_NS, OBO, SULO, curie_to_iri, hto

QUALITY_COLUMNS = {
    "sweetness": "0000111",
    "sourness": "0000112",
    "bitterness": "0000114",
    "astringency": "0000141",
}
PROP_STATUS = {"none": "0000012", "medium": "0000013", "strong": "0000014"}
CONFOUNDERS = {"current_smoker": "0000022", "recent_smell_loss": "0000049"}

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
            samples[sid] = (curie_to_iri(curie), (row.get("label") or "").strip())
    return samples


def check_range(row: dict, col: str, lo: int, hi: int) -> Decimal:
    raw = (row.get(col) or "").strip()
    try:
        val = Decimal(raw)
    except InvalidOperation as exc:
        raise SheetError(f"row {row['participant_id']}/{row['sample_id']}: "
                         f"{col} is {raw!r}, expected a number") from exc
    if not val.is_finite() or not lo <= val <= hi:
        raise SheetError(f"row {row['participant_id']}/{row['sample_id']}: "
                         f"{col} is {val:g}, outside the permitted range {lo:g}-{hi:g}")
    return val


def add_rating(graph: Graph, rating: URIRef, rating_class: URIRef, value: Decimal, scale: URIRef) -> None:
    graph.add((rating, RDF.type, rating_class))
    graph.add((rating, SULO.hasValue, Literal(value, datatype=XSD.decimal)))
    graph.add((rating, SULO.refersTo, scale))


def convert(csv_path: pathlib.Path, out_path: pathlib.Path, session_id: str,
            samples_path: pathlib.Path | None = None) -> int:
    samples = load_samples(samples_path or default_samples_path(csv_path))
    g = Graph()
    g.bind("tasteo", HTO_NS)
    g.bind("obo", OBO)
    g.bind("ex", EX)
    g.bind("sulo", SULO)
    session = EX[f"session/{session_id}"]
    g.add((session, RDF.type, hto("0000017")))
    intensity_scale = EX[f"scale/{session_id}/glms"]
    hedonic_scale = EX[f"scale/{session_id}/hedonic"]
    minute = EX["unit/minute"]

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
            reporting = EX[f"reporting/{session_id}/{pid}/{sid}"]
            sample = EX[f"sample/{session_id}/{sid}"]
            experience = EX[f"experience/{session_id}/{pid}/{sid}"]
            taster_role = EX[f"event/{session_id}/{pid}/{sid}/role/taster"]
            stimulus_role = EX[f"event/{session_id}/{pid}/{sid}/role/stimulus"]

            g.add((event, RDF.type, hto("0000001")))
            g.add((reporting, RDF.type, hto("0000042")))
            g.add((sample, RDF.type, hto("0000003")))
            g.add((person, RDF.type, SULO.SpatialObject))
            g.add((experience, RDF.type, hto("0000040")))
            g.add((intensity_scale, RDF.type, hto("0000300")))
            g.add((hedonic_scale, RDF.type, hto("0000302")))
            food = samples.get(sid)
            if food is not None:
                g.add((sample, RDF.type, food[0]))
                if food[1]:
                    g.add((sample, RDFS.label, Literal(food[1])))
            g.add((event, SULO.hasParticipant, taster_role))
            g.add((event, SULO.hasParticipant, stimulus_role))
            g.add((taster_role, RDF.type, hto("0000002")))
            g.add((taster_role, SULO.isFeatureOf, person))
            g.add((stimulus_role, RDF.type, hto("0000041")))
            g.add((stimulus_role, SULO.isFeatureOf, sample))
            g.add((session, SULO.hasDirectPart, event))
            g.add((session, SULO.hasDirectPart, reporting))
            g.add((event, SULO.precedes, reporting))
            g.add((event, SULO.hasDirectPart, experience))

            order = check_range(row, "sample_order", 1, 99)
            if order != order.to_integral_value():
                raise SheetError(f"row {pid}/{sid}: sample_order must be a whole number")
            order_datum = EX[f"data/{session_id}/{pid}/{sid}/order"]
            g.add((order_datum, RDF.type, hto("0000046")))
            g.add((order_datum, SULO.refersTo, event))
            g.add((order_datum, SULO.hasValue, Literal(int(order), datatype=XSD.positiveInteger)))

            duration = EX[f"data/{session_id}/{pid}/{sid}/since-opening"]
            g.add((duration, RDF.type, hto("0000047")))
            g.add((duration, SULO.refersTo, event))
            g.add((duration, SULO.hasValue, Literal(check_range(row, "minutes_since_opening", 0, 10000),
                                                   datatype=XSD.decimal)))
            g.add((duration, SULO.hasDirectPart, minute))
            g.add((minute, RDF.type, OBO.UO_0000031))
            g.add((minute, RDF.type, SULO.Unit))

            status = PROP_STATUS.get((row.get("prop_strip") or "").strip().lower())
            if status is not None:
                status_record = EX[f"status/{session_id}/{pid}"]
                value = Literal(str(hto(status)), datatype=XSD.anyURI)
                previous = g.value(status_record, SULO.hasValue)
                if previous is not None and previous != value:
                    raise SheetError(f"row {pid}/{sid}: conflicting PROP status in this session")
                g.add((status_record, RDF.type, hto("0000045")))
                g.add((status_record, SULO.refersTo, person))
                g.add((status_record, SULO.refersTo, session))
                g.add((status_record, SULO.hasValue, value))
            for col, confounder in CONFOUNDERS.items():
                if (row.get(col) or "").strip().lower() == "yes":
                    record = EX[f"confounder/{session_id}/{pid}/{confounder}"]
                    g.add((record, RDF.type, hto(confounder)))
                    g.add((record, SULO.refersTo, person))
                    g.add((record, SULO.refersTo, session))

            for col, quality in QUALITY_COLUMNS.items():
                value = check_range(row, col, 0, 100)
                assertion = EX[f"assertion/{session_id}/{pid}/{sid}/{col}"]
                rating = EX[f"rating/{session_id}/{pid}/{sid}/{col}"]
                g.add((assertion, RDF.type, hto("0000005")))
                g.add((assertion, SULO.refersTo, experience))
                g.add((assertion, SULO.refersTo, hto(quality)))
                g.add((assertion, SULO.hasDirectPart, rating))
                add_rating(g, rating, hto("0000006"), value, intensity_scale)
                g.add((reporting, SULO.hasParticipant, assertion))
                written += 1

            aftertaste = (row.get("aftertaste_present") or "").strip().lower()
            if aftertaste in ("yes", "no"):
                assertion = EX[f"assertion/{session_id}/{pid}/{sid}/aftertaste"]
                presence = EX[f"data/{session_id}/{pid}/{sid}/aftertaste"]
                g.add((assertion, RDF.type, hto("0000005")))
                g.add((assertion, SULO.refersTo, experience))
                g.add((assertion, SULO.refersTo, hto("0000213")))
                g.add((assertion, SULO.refersTo, hto("0000152")))
                g.add((assertion, SULO.hasDirectPart, presence))
                g.add((presence, RDF.type, hto("0000048")))
                g.add((presence, SULO.hasValue, Literal(aftertaste == "yes")))
                g.add((reporting, SULO.hasParticipant, assertion))
                written += 1

            liking = EX[f"liking/{session_id}/{pid}/{sid}"]
            liking_report = EX[f"assertion/{session_id}/{pid}/{sid}/liking"]
            g.add((liking_report, RDF.type, hto("0000043")))
            g.add((liking_report, SULO.refersTo, event))
            g.add((liking_report, SULO.hasDirectPart, liking))
            g.add((reporting, SULO.hasParticipant, liking_report))
            add_rating(g, liking, hto("0000007"), check_range(row, "liking", 1, 9), hedonic_scale)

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
