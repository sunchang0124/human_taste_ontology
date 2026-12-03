#!/usr/bin/env python3
"""Turn a ChemTastesDB `Taste` descriptor into TasteO (quality, polarity) pairs.

The descriptor is free text such as "Sweet(2); Slightly sweet", "Sweet/Bitter",
"Heating, pungent, and tingling" or "Sour > Astringent > Umami > Bitter".
`tokenise` normalises it to lower-case tokens; `classify` looks each token up in
src/kg/chemtastes_descriptors.tsv. An unmapped token is an error (D-K1)."""
from __future__ import annotations
import csv, pathlib, re
SRC = pathlib.Path(__file__).resolve().parents[2] / "src" / "kg"
MAP = SRC / "chemtastes_descriptors.tsv"
INTENSIFIERS = re.compile(r"^(very|slightly|extremely|moderately|somewhat|strongly|intensely|faintly|"
                          r"highly|barely|entirely|feebly|faint|slight|weak|weakly|strong|low|less|fairly|"
                          r"obvious|indistinct|intense)\s+")
CODE = re.compile(r"\(\s*\d+(\.\d+)?\s*\)")          # (2), (6.0): ChemTastesDB reference codes
QUALIFIER_PARENS = re.compile(r"\((neutral|slight)\)")  # pH / strength qualifiers, not tastes


class UnmappedDescriptor(ValueError):
    pass


def tokenise(taste: str) -> list[str]:
    t = (taste or "").lower()
    t = CODE.sub(" ", t)
    t = QUALIFIER_PARENS.sub(" ", t)
    t = t.replace("(", ";").replace(")", ";")
    t = re.sub(r"\s+with\s+|\s+and\s+|\s*>\s*|\s*=\s*", ";", t)
    out = []
    for part in re.split(r"[;/,]", t):
        p = re.sub(r"\s+", " ", part).strip(" .")
        if not p:
            continue
        p = INTENSIFIERS.sub("", p)
        out.append(p)
    return out


def load_map(path: pathlib.Path = MAP) -> dict[str, tuple[str, str]]:
    with open(path) as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    m = {}
    for r in rows:
        pol = r["polarity"].strip()
        if pol not in ("present", "absent", "skip"):
            raise ValueError(f"{path}: bad polarity {pol!r} for {r['descriptor']!r}")
        m[r["descriptor"].strip().lower()] = (pol, r["quality"].strip())
    return m


def classify(taste: str, mapping: dict[str, tuple[str, str]]) -> set[tuple[str, str]]:
    out = set()
    for tok in tokenise(taste):
        if tok not in mapping:
            raise UnmappedDescriptor(tok)
        pol, quality = mapping[tok]
        if pol != "skip":
            out.add((quality.split(":")[-1], pol))
    return out
