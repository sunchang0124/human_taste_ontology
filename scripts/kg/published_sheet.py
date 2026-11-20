#!/usr/bin/env python3
"""Read and validate the curation sheets of the Perception-evidence KG.

One sheet per paper (data/raw/published/pmid<id>.csv), one row per printed
number. A sheet is read whole and every problem is reported at once, each as
<file>:<physical line>: <text>; a sheet with any problem yields no rows."""
from __future__ import annotations
import csv, pathlib, re, sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from hto_common import ROOT, sheet_rows, template_rows  # noqa: E402

RAW = ROOT / "data" / "raw" / "published"
SRC = ROOT / "src" / "kg"

COLUMNS = ("group_label", "group_kind", "n", "result_type", "threshold_kind", "quality", "compound",
           "concentration", "concentration_unit", "stimulus_form", "agent", "agent_condition", "rule",
           "taster_status", "method", "statistic", "value", "dispersion", "dispersion_type", "unit",
           "locator", "printed", "checked", "note")
STUDY_COLUMNS = ("pmid", "pmcid", "doi", "first_author", "year", "journal", "country", "population",
                 "n_total", "access", "status", "note")
GROUP_KINDS = ("diplotype", "status", "population")
RESULT_TYPES = ("threshold", "intensity", "status distribution")
THRESHOLD_KINDS = ("detection", "recognition", "unspecified")
STATISTICS = ("mean", "median", "geometric mean", "least-squares mean", "mean of transformed ratings",
              "count", "percentage")
DISPERSIONS = ("SD", "SE", "IQR", "range", "unstated")
CONC_UNITS = ("mM", "µM")
# Sheet value -> ontology class. A two-way taster/non-taster split does not say
# medium or super, so "PROP taster" maps to the parent class 'taster status'.
TASTER_STATUS = {"PROP non-taster": "0000012", "PROP medium taster": "0000013",
                 "PROP super-taster": "0000014", "PROP taster": "0000011"}
ACCESS = ("bioc", "pmc-html", "publisher")
STATUS = ("pending", "curated", "figure-only", "no-full-text", "excluded")
STAMP = re.compile(r"^(machine:\d{4}-\d{2}-\d{2}|human:[A-Za-z]{2,4}:\d{4}-\d{2}-\d{2})$")
RULE = re.compile(r"^HTO:\d{7}$")


class SheetError(Exception):
    pass


@dataclass(frozen=True)
class Row:
    pmid: str
    line: int
    group_label: str
    group_kind: str
    n: int | None
    result_type: str
    threshold_kind: str
    quality: str            # HTO local id, or "" when the row names none
    compound: str
    concentration: Decimal | None
    concentration_unit: str
    stimulus_form: str
    agent: str
    agent_condition: str
    rule: str
    taster_status: str
    method: str
    statistic: str
    value: Decimal
    dispersion: Decimal | None
    dispersion_type: str
    unit: str
    locator: str
    printed: str
    checked: str
    note: str


def load_qualities() -> dict[str, str]:
    """Lower-cased label and CURIE -> local id, for every HTO quality."""
    index: dict[str, str] = {}
    for row in template_rows("qualities.tsv"):
        local = row["ID"].split(":", 1)[1]
        index[row["LABEL"].strip().lower()] = local
        index[row["ID"].strip().lower()] = local
    return index


def load_studies(path: pathlib.Path = RAW / "studies.tsv") -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path, newline="") as fh:
        return {r["pmid"].strip(): r for r in csv.DictReader(fh, delimiter="\t")}


def load_compounds(path: pathlib.Path = SRC / "published_compounds.tsv") -> dict[str, str]:
    if not path.exists():
        return {}
    with open(path, newline="") as fh:
        return {r["name"].strip(): r["chebi"].strip() for r in csv.DictReader(fh, delimiter="\t")}


def sheet_paths(raw: pathlib.Path = RAW) -> list[pathlib.Path]:
    return sorted(raw.glob("pmid*.csv"), key=lambda p: p.name)


def _number(text: str) -> Decimal | None:
    try:
        d = Decimal(text)
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def read_sheet(path: pathlib.Path, compounds: dict[str, str]) -> list[Row]:
    name = path.name
    pmid = path.stem.removeprefix("pmid")
    qualities = load_qualities()
    problems: list[str] = []
    rows: list[Row] = []
    with open(path, newline="") as fh:
        fields, records = sheet_rows(fh)
        if tuple(fields) != COLUMNS:
            raise SheetError(f"{name}:1: columns differ from the sheet format (expected {','.join(COLUMNS)})")
        for line, raw in records:
            c = {k: (raw.get(k) or "").strip() for k in COLUMNS}
            bad: list[str] = []

            def choice(col: str, allowed, required: bool = True) -> None:
                if c[col] and c[col] not in allowed:
                    bad.append(f"unknown {col} '{c[col]}'")
                elif required and not c[col]:
                    bad.append(f"{col} is empty")

            for col in ("group_label", "locator", "printed"):
                if not c[col]:
                    bad.append(f"{col} is empty")
            choice("group_kind", GROUP_KINDS); choice("result_type", RESULT_TYPES)
            choice("statistic", STATISTICS); choice("threshold_kind", THRESHOLD_KINDS, required=False)
            choice("dispersion_type", DISPERSIONS, required=False)
            choice("taster_status", TASTER_STATUS, required=False)
            choice("concentration_unit", CONC_UNITS, required=False)

            n = None
            if c["n"]:
                if c["n"].isdigit():
                    n = int(c["n"])
                else:
                    bad.append(f"n '{c['n']}' is not a whole number")
            value = _number(c["value"])
            if value is None:
                bad.append(f"value '{c['value']}' is not a number")
            elif not c["unit"]:
                bad.append("value without unit")
            dispersion = None
            if c["dispersion"]:
                dispersion = _number(c["dispersion"])
                if dispersion is None:
                    bad.append(f"dispersion '{c['dispersion']}' is not a number")
                if not c["dispersion_type"]:
                    bad.append("dispersion without dispersion_type")
            elif c["dispersion_type"]:
                bad.append("dispersion_type without dispersion")
            concentration = None
            if c["concentration"]:
                concentration = _number(c["concentration"])
                if concentration is None:
                    bad.append(f"concentration '{c['concentration']}' is not a number")
                if not c["concentration_unit"]:
                    bad.append("concentration without concentration_unit")
            elif c["concentration_unit"]:
                bad.append("concentration_unit without concentration")

            quality = ""
            if c["quality"]:
                quality = qualities.get(c["quality"].lower(), "")
                if not quality:
                    bad.append(f"unknown quality '{c['quality']}'")
            for col in ("compound", "agent"):
                if c[col] and c[col] not in compounds:
                    bad.append(f"unknown {col} '{c[col]}'")

            kind = c["result_type"]
            if kind == "threshold" and not c["threshold_kind"]:
                bad.append("threshold row needs threshold_kind")
            if kind != "threshold" and c["threshold_kind"]:
                bad.append("threshold_kind is only for threshold rows")
            if kind in ("threshold", "intensity"):
                if not c["quality"]:
                    bad.append(f"{kind} row needs quality")
                if not c["compound"]:
                    bad.append(f"{kind} row needs compound")
            if kind == "status distribution" and not c["taster_status"]:
                bad.append("status distribution row needs taster_status")
            if kind != "status distribution" and c["taster_status"]:
                bad.append("taster_status is only for status distribution rows")
            if c["rule"]:
                if not c["agent"]:
                    bad.append("rule without agent")
                if not RULE.match(c["rule"]):
                    bad.append(f"rule '{c['rule']}' is not an HTO CURIE")
            if c["agent_condition"] and not c["agent"]:
                bad.append("agent_condition without agent")
            if c["agent"] and kind != "intensity":
                bad.append("agent is only for intensity rows")
            if c["checked"] and not STAMP.match(c["checked"]):
                bad.append(f"bad checked stamp '{c['checked']}'")

            if bad:
                problems += [f"{name}:{line}: {b}" for b in bad]
                continue
            rows.append(Row(pmid=pmid, line=line, n=n, value=value, dispersion=dispersion,
                            concentration=concentration, quality=quality,
                            **{k: c[k] for k in COLUMNS
                               if k not in ("n", "value", "dispersion", "concentration", "quality")}))
    if problems:
        raise SheetError("\n".join(problems))
    return rows
