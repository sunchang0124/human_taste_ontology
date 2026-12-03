#!/usr/bin/env python3
"""Literature coverage of the TasteO taste lexicon.

`data/raw/coverage/descriptors.tsv` lists the sensory descriptors that 30
recent sensory papers print in their attribute tables, one row per paper and
descriptor. Each in-scope descriptor is scored against the TasteO taste qualities:

  exact         the whole descriptor equals a label or exact synonym
  related       the whole descriptor equals a related synonym: a near
                equivalent that TasteO does not treat as the same thing
                ("acid" for sourness, "savory" for umami)
  broader       TasteO has no such term, only a parent that covers it
  none          TasteO has nothing for it
  out of scope  not a taste, chemesthetic or temporal taste quality (aroma,
                texture, appearance, ...); the note says which

`exact` and `related` are never typed by hand: `assign` writes them where the
lexicon matches, and `problems` rejects a sheet whose rows disagree with the
lexicon. Matching is on the whole descriptor, so "sweet" does not match inside
"bittersweet" or "sweet aroma"."""
from __future__ import annotations
import argparse, collections, csv, pathlib, re, sys
import rdflib
from rdflib.namespace import RDFS

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from hto_common import HTO_NS  # noqa: E402

SHEET = ROOT / "data" / "raw" / "coverage" / "descriptors.tsv"
PAPERS = ROOT / "data" / "raw" / "coverage" / "papers.tsv"
REPORT = ROOT / "docs" / "evaluation" / "coverage.md"
COLUMNS = ["pmid", "descriptor", "locator", "modality", "hto_term", "match", "note"]
MATCH = ("exact", "related", "broader", "none", "out of scope")
IN_SCOPE = ("exact", "related", "broader", "none")
QUALITY_ROOT = "0000100"
EXACT_SYNONYM = rdflib.URIRef("http://www.geneontology.org/formats/oboInOwl#hasExactSynonym")
RELATED_SYNONYM = rdflib.URIRef("http://www.geneontology.org/formats/oboInOwl#hasRelatedSynonym")
SELECTION = ROOT / "data" / "raw" / "coverage" / "selection.md"


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("-", " ").replace("‐", " ")).strip().casefold()


def lexicon(owl: pathlib.Path, kind: str = "exact") -> dict[str, str]:
    """Normalised name -> CURIE, for the taste qualities (TASTEO:0000100 and
    everything under it). kind="exact": labels and exact synonyms;
    "label": labels only; "related": related synonyms."""
    g = rdflib.Graph(); g.parse(owl)
    predicates = {"exact": (RDFS.label, EXACT_SYNONYM), "label": (RDFS.label,), "related": (RELATED_SYNONYM,)}[kind]
    root = rdflib.URIRef(HTO_NS + QUALITY_ROOT)
    terms, todo = {root}, [root]
    while todo:
        for child in g.subjects(RDFS.subClassOf, todo.pop()):
            if isinstance(child, rdflib.URIRef) and child not in terms:
                terms.add(child); todo.append(child)
    out = {}
    for t in sorted(terms):
        curie = "TASTEO:" + str(t)[len(HTO_NS):]
        for name in [n for p in predicates for n in g.objects(t, p)]:
            key = norm(str(name))
            if key in out and out[key] != curie:
                raise ValueError(f"{name!r} names both {out[key]} and {curie}")
            out[key] = curie
    return out


def match_exact(descriptor: str, lex: dict[str, str]) -> str | None:
    return lex.get(norm(descriptor))


AFTERTASTE = "TASTEO:0000152"
AFTERTASTE_NOTE = "a quality-specific aftertaste; TasteO has aftertaste and lingering bitterness only"


def score(row: dict, lex: dict[str, str], rel: dict[str, str]) -> tuple[str, str] | None:
    """(term, match) that the lexicon fixes for this row, or None when it fixes
    nothing. A taste word filed under aftertaste ("sweet" as an aftertaste) is
    a sweet aftertaste, not sweetness: TasteO covers it only by the parent term."""
    term = match_exact(row["descriptor"], lex); near = match_exact(row["descriptor"], rel)
    if row["modality"] == "aftertaste" and (term or near) and term != AFTERTASTE:
        return AFTERTASTE, "broader"
    if term:
        return term, "exact"
    if near:
        return near, "related"
    return None


def read(path: pathlib.Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write(path: pathlib.Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        w.writeheader(); w.writerows(rows)


def assign(path: pathlib.Path, owl: pathlib.Path) -> int:
    """Set `exact` (and the term) on every row the lexicon matches; a row that
    was `exact` and no longer matches goes back to `none`. Out-of-scope rows
    are left alone: scope is decided before matching, not by it."""
    lex = lexicon(owl); rel = lexicon(owl, "related"); rows = read(path); changed = 0
    for r in rows:
        if r["match"] == "out of scope":
            continue
        fixed = score(r, lex, rel)
        new = fixed or (("", "none") if r["match"] in ("exact", "related") else (r["hto_term"], r["match"]))
        if (r["hto_term"], r["match"]) != new:
            r["hto_term"], r["match"] = new; changed += 1
        if fixed == (AFTERTASTE, "broader") and AFTERTASTE_NOTE not in r["note"]:
            r["note"] = AFTERTASTE_NOTE + ("; " + r["note"] if r["note"].strip() else "")
    write(path, rows)
    return changed


def problems(path: pathlib.Path, papers: pathlib.Path, owl: pathlib.Path) -> list[str]:
    lex = lexicon(owl); rel = lexicon(owl, "related"); known = set(lex.values()); registered = {r["pmid"] for r in read(papers)}
    out, seen = [], set()
    for n, r in enumerate(read(path), start=2):
        where = f"{path.name}:{n} {r['descriptor']!r}"
        if r["pmid"] not in registered:
            out.append(f"{where}: paper {r['pmid']} is not in {papers.name}")
        if not r["descriptor"].strip() or not r["locator"].strip():
            out.append(f"{where}: descriptor and locator are required")
        if r["match"] not in MATCH:
            out.append(f"{where}: match {r['match']!r} is not one of {MATCH}"); continue
        key = (r["pmid"], norm(r["descriptor"]), r["modality"])
        if key in seen:
            out.append(f"{where}: listed twice for paper {r['pmid']} and modality {r['modality']}")
        seen.add(key)
        fixed = score(r, lex, rel) if r["match"] != "out of scope" else None   # scope is decided before matching
        if r["match"] == "out of scope":
            pass
        elif fixed == (AFTERTASTE, "broader") and (r["hto_term"], r["match"]) != fixed:
            out.append(f"{where}: a taste word filed under aftertaste is broader -> {AFTERTASTE}, not {r['match']} {r['hto_term']}")
        elif fixed and fixed[1] == "exact" and (r["hto_term"], r["match"]) != fixed:
            out.append(f"{where}: has an exact match ({fixed[0]}) but is marked {r['match']} {r['hto_term']}".rstrip())
        elif fixed and fixed[1] == "related" and (r["hto_term"], r["match"]) != fixed:
            out.append(f"{where}: is a related synonym of {fixed[0]} but is marked {r['match']} {r['hto_term']}".rstrip())
        elif not fixed and r["match"] in ("exact", "related"):
            out.append(f"{where}: marked {r['match']} for {r['hto_term']}, but the lexicon gives no match")
        if r["match"] == "broader" and r["hto_term"] not in known:
            out.append(f"{where}: broader term {r['hto_term']} is not an TasteO taste quality")
        if r["match"] == "broader" and not r["note"].strip():
            out.append(f"{where}: a broader match must say why in the note")
        if r["match"] == "out of scope" and not r["note"].strip():
            out.append(f"{where}: out-of-scope rows must say why in the note")
        if r["match"] in ("none", "out of scope") and r["hto_term"].strip():
            out.append(f"{where}: {r['match']} rows carry no term")
    return out


def coverage(path: pathlib.Path) -> dict:
    rows = read(path)
    counts = {m: sum(1 for r in rows if r["match"] == m) for m in MATCH}
    miss_rows, miss_papers = collections.Counter(), collections.defaultdict(set)
    for r in rows:
        if r["match"] == "none":
            miss_rows[norm(r["descriptor"])] += 1; miss_papers[norm(r["descriptor"])].add(r["pmid"])
    misses = sorted(((d, n, len(miss_papers[d])) for d, n in miss_rows.items()), key=lambda x: (-x[2], -x[1], x[0]))
    return {"counts": counts, "in_scope": sum(counts[m] for m in IN_SCOPE),
            "rows": len(rows), "papers": len({r["pmid"] for r in rows}), "misses": misses}


def _pct(n: int, d: int) -> str:
    return f"{100 * n / d:.1f}%" if d else "n/a"


def report(path: pathlib.Path, papers: pathlib.Path, owl: pathlib.Path) -> str:
    c = coverage(path); rows = read(path); n = c["in_scope"]
    out = ["# Literature coverage of the TasteO taste lexicon", "",
           "Generated by `scripts/coverage.py` from `data/raw/coverage/descriptors.tsv`; `make coverage` refreshes it.", ""]
    if SELECTION.exists():
        out += [SELECTION.read_text().strip(), ""]
    out += ["## Result", "",
            f"{c['papers']} papers, {c['rows']} descriptor rows (one per paper and descriptor). "
            f"{c['counts']['out of scope']} rows are out of scope (aroma, flavour notes, texture, appearance and other "
            f"non-taste attributes), leaving {n} in-scope rows: taste, chemesthetic and temporal taste descriptors.", "",
            f"Coverage of {n} in-scope rows:", "",
            "| Match | Rows | Share |", "|---|---|---|"]
    for m in IN_SCOPE:
        out.append(f"| {m} | {c['counts'][m]} | {_pct(c['counts'][m], n)} |")
    labels = lexicon(owl, "label")
    by_label = sum(1 for r in rows if r["match"] == "exact" and match_exact(r["descriptor"], labels))
    out += ["", "`exact`: the whole descriptor equals an TasteO label or exact synonym. `related`: it equals a related "
            "synonym, a near equivalent TasteO does not treat as identical. `broader`: TasteO has only a parent term. "
            "`none`: TasteO has no term.", "",
            f"**How to read the exact share.** {by_label} of the {c['counts']['exact']} exact matches hold on TasteO's labels "
            f"alone ({_pct(by_label, n)} of in-scope rows). TasteO labels are nouns (\"bitterness\") and these papers "
            "mostly print adjectives (\"bitter\"). The adjective forms were added to TasteO as synonyms after reading "
            "these papers, so the exact and related shares describe the lexicon after that revision; they are not an "
            "independent test of it. The study measures the lexicon against what these papers print and does not "
            "claim the lexicon is complete.", ""]
    by_term = collections.Counter(r["hto_term"] for r in rows if r["match"] in ("exact", "related"))
    lex_labels = {}
    g = rdflib.Graph(); g.parse(owl)
    for curie in by_term:
        lex_labels[curie] = str(g.value(rdflib.URIRef(HTO_NS + curie.split(":")[1]), RDFS.label))
    out += ["## Terms that were matched (exact or related)", "", "| TasteO term | Label | Rows |", "|---|---|---|"]
    for curie, k in sorted(by_term.items(), key=lambda x: (-x[1], x[0])):
        out.append(f"| `{curie}` | {lex_labels[curie]} | {k} |")
    broader = [r for r in rows if r["match"] == "broader"]
    if broader:
        out += ["", "## Descriptors covered only by a broader term", "", "| Descriptor | Paper | Broader TasteO term | Why |", "|---|---|---|---|"]
        for r in sorted(broader, key=lambda r: (norm(r["descriptor"]), r["pmid"])):
            out.append(f"| {r['descriptor']} | PMID:{r['pmid']} | `{r['hto_term']}` | {r['note']} |")
    out += ["", "## Descriptors with no TasteO term", "", "| Descriptor | Rows | Papers |", "|---|---|---|"]
    for d, k, p in c["misses"]:
        out.append(f"| {d} | {k} | {p} |")
    scope = collections.Counter(r["modality"] for r in rows if r["match"] == "out of scope")
    out += ["", "## Out-of-scope rows by modality", "", "| Modality | Rows |", "|---|---|"]
    for m, k in sorted(scope.items(), key=lambda x: (-x[1], x[0])):
        out.append(f"| {m} | {k} |")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["assign", "check", "report"])
    a = ap.parse_args()
    owl = ROOT / "tasteo.owl"
    if a.command == "assign":
        print(f"{assign(SHEET, owl)} rows changed")
    found = problems(SHEET, PAPERS, owl)
    for p in found:
        print(p, file=sys.stderr)
    if found:
        return 1
    if a.command == "report":
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(report(SHEET, PAPERS, owl)); print(f"wrote {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
