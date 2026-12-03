#!/usr/bin/env python3
"""Turn the stamped rows of the curation sheets into the Perception-evidence KG.

Each row of data/raw/published/pmid<id>.csv is one number printed in a paper.
A row whose `checked` column carries a stamp becomes a group result claim in
kg/perception.ttl; a row without one is left out and named in the gap report.
Any malformed sheet stops the build before anything is written. Offline."""
from __future__ import annotations
import argparse, pathlib, re, sys
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import EX, KG, OBO, PROV, ROOT, bind_kg, hto, new_activity  # noqa: E402
from hto_common import add_provenance, curie_to_iri, load_curator, source_iri, template_rows  # noqa: E402
from published_sheet import (RAW, TASTER_STATUS, Row, SheetError, load_compounds, load_studies,  # noqa: E402
                             read_sheet, sheet_paths)

LITERATURE = "0000241"
CLAIM_CLASS = {"threshold": "0000437", "intensity": "0000438", "status distribution": "0000439"}
GROUP_CLASS = {"diplotype": "0000222", "status": "0000223", "population": "0000220"}
# Only these three labels name a diplotype the ontology defines (D-V5).
NAMED_DIPLOTYPES = {"PAV/PAV": "0000037", "PAV/AVI": "0000038", "AVI/AVI": "0000039"}
UNITS = {"mM": OBO["UO_0000063"], "µM": OBO["UO_0000064"]}
NOT_CURATED = ("figure-only", "no-full-text", "excluded", "pending")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")


def quality_parents() -> dict[str, str]:
    return {r["ID"].split(":", 1)[1]: r["SC %"].split(":", 1)[1]
            for r in template_rows("qualities.tsv") if r["SC %"].startswith("TASTEO:")}


def quality_labels() -> dict[str, str]:
    return {r["ID"].split(":", 1)[1]: r["LABEL"].strip() for r in template_rows("qualities.tsv")}


def rule_targets() -> dict[str, str]:
    """Rule CURIE -> local id of its target quality."""
    return {r["ID"].strip(): r["target"].split(":", 1)[1]
            for r in template_rows("interactions.tsv") if (r.get("target") or "").startswith("TASTEO:")}


def _related(a: str, b: str, parents: dict[str, str]) -> bool:
    """True when the two qualities are the same or one is a kind of the other."""
    def ancestors(q):
        seen = [q]
        while seen[-1] in parents:
            seen.append(parents[seen[-1]])
        return seen
    return a in ancestors(b) or b in ancestors(a)


def convert(raw: pathlib.Path, out: pathlib.Path, gaps: pathlib.Path) -> tuple[int, int]:
    studies = load_studies(raw / "studies.tsv")
    compounds = load_compounds()
    parents, labels, targets = quality_parents(), quality_labels(), rule_targets()
    problems: list[str] = []
    sheets: dict[str, list[Row]] = {}
    for path in sheet_paths(raw):
        pmid = path.stem.removeprefix("pmid")
        if pmid not in studies:
            problems.append(f"{path.name}: no row in studies.tsv for PMID {pmid}"); continue
        try:
            sheets[path.name] = read_sheet(path, compounds)
        except SheetError as e:
            problems.append(str(e))

    # Cross-row checks, over every row whether stamped or not.
    for name, rows in sheets.items():
        sizes: dict[str, tuple[int, int]] = {}
        slugs: dict[str, str] = {}
        kinds: dict[str, tuple[str, int]] = {}
        access = studies[rows[0].pmid]["access"] if rows else ""
        for r in rows:
            if r.checked.startswith("machine:") and access != "bioc":
                problems.append(f"{name}:{r.line}: machine stamp on a study whose access is '{access}'; "
                                f"only a person can check this paper")
            first_kind = kinds.setdefault(r.group_label, (r.group_kind, r.line))
            if first_kind[0] != r.group_kind:
                problems.append(f"{name}:{r.line}: group '{r.group_label}' is '{r.group_kind}' here "
                                f"but '{first_kind[0]}' on line {first_kind[1]}")
            s = slug(r.group_label)
            if slugs.setdefault(s, r.group_label) != r.group_label:
                problems.append(f"{name}:{r.line}: group '{r.group_label}' and group '{slugs[s]}' "
                                f"would share one node; make the labels differ by more than punctuation")
            if r.n is not None:
                first = sizes.setdefault(r.group_label, (r.n, r.line))
                if first[0] != r.n:
                    problems.append(f"{name}:{r.line}: group '{r.group_label}' has n {r.n} "
                                    f"but line {first[1]} says {first[0]}")
            if r.rule:
                if r.rule not in targets:
                    problems.append(f"{name}:{r.line}: unknown rule {r.rule}")
                elif not _related(targets[r.rule], r.quality, parents):
                    problems.append(f"{name}:{r.line}: rule {r.rule} targets {labels[targets[r.rule]]}, "
                                    f"but the row rates {labels[r.quality]}")
    if problems:
        raise SheetError("\n".join(problems))

    g = Graph(); bind_kg(g)
    curator = load_curator()
    activity = new_activity(g, "published2rdf", curator, [])
    written, held = 0, []
    by_type = dict.fromkeys(CLAIM_CLASS, 0)
    for name, rows in sheets.items():
        for r in rows:
            if not r.checked:
                held.append((name, r)); continue
            meta = studies[r.pmid]
            study = EX[f"study/pmid{r.pmid}"]
            pubmed = source_iri(f"PMID:{r.pmid}")
            g.add((study, RDF.type, hto("0000441")))
            g.add((study, RDFS.label, Literal(f"{meta['first_author']} {meta['year']}, {meta['journal']}")))
            g.add((study, DCTERMS.source, pubmed)); g.add((study, PROV.wasDerivedFrom, pubmed))
            if meta.get("population", "").strip():
                g.add((study, RDFS.comment, Literal(meta["population"].strip())))
            if meta.get("country", "").strip():
                g.add((study, DCTERMS.spatial, Literal(meta["country"].strip())))

            group = EX[f"study/pmid{r.pmid}/group/{slug(r.group_label)}"]
            g.add((group, RDF.type, hto(GROUP_CLASS[r.group_kind])))
            g.add((group, RDFS.label, Literal(r.group_label)))
            if r.group_kind == "diplotype":
                printed = r.group_label.removeprefix("TAS2R38 ").strip()
                # haplotype order carries no meaning: AVI/PAV is PAV/AVI
                known = NAMED_DIPLOTYPES.get(printed) or NAMED_DIPLOTYPES.get("/".join(reversed(printed.split("/"))))
                if known:
                    g.add((group, hto("0000065"), hto(known)))
                else:
                    d = EX[f"study/pmid{r.pmid}/diplotype/{slug(r.group_label)}"]
                    g.add((d, RDF.type, hto("0000015"))); g.add((d, RDFS.label, Literal(r.group_label)))
                    g.add((group, hto("0000065"), d))

            claim = EX[f"study/pmid{r.pmid}/result/{r.key}"]
            g.add((claim, RDF.type, hto(CLAIM_CLASS[r.result_type])))
            g.add((claim, hto("0000614"), group)); g.add((claim, hto("0000615"), study))
            g.add((claim, hto("0000616"), Literal(r.value, datatype=XSD.decimal)))
            g.add((claim, hto("0000617"), Literal(r.statistic)))
            g.add((claim, hto("0000620"), Literal(r.unit)))
            g.add((claim, hto("0000622"), Literal(r.locator)))
            if r.dispersion is not None:
                g.add((claim, hto("0000618"), Literal(r.dispersion, datatype=XSD.decimal)))
                g.add((claim, hto("0000619"), Literal(r.dispersion_type)))
            if r.compound:
                g.add((claim, hto("0000601"), curie_to_iri(compounds[r.compound])))
            if r.quality:
                g.add((claim, hto("0000602"), hto(r.quality)))
            if r.concentration is not None:
                g.add((claim, hto("0000606"), Literal(r.concentration, datatype=XSD.decimal)))
                g.add((claim, hto("0000607"), UNITS[r.concentration_unit]))
            for prop, text in (("0000623", r.stimulus_form), ("0000624", r.method),
                               ("0000626", r.agent_condition), ("0000628", r.threshold_kind)):
                if text:
                    g.add((claim, hto(prop), Literal(text)))
            if r.agent:
                g.add((claim, hto("0000625"), curie_to_iri(compounds[r.agent])))
            if r.rule:
                g.add((claim, hto("0000629"), curie_to_iri(r.rule)))
            if r.taster_status:
                g.add((claim, hto("0000627"), hto(TASTER_STATUS[r.taster_status])))
                g.add((claim, RDFS.label, Literal(r.taster_status)))
            if r.note:
                g.add((claim, RDFS.comment, Literal(r.note)))
            add_provenance(g, claim, f"PMID:{r.pmid}", LITERATURE, curator)
            g.add((claim, PROV.wasGeneratedBy, activity))
            written += 1; by_type[r.result_type] += 1

    # Group sizes: one per group, from any stamped row that states it.
    for name, rows in sheets.items():
        for r in rows:
            group = EX[f"study/pmid{r.pmid}/group/{slug(r.group_label)}"]
            if r.checked and r.n is not None:
                g.add((group, hto("0000621"), Literal(r.n, datatype=XSD.integer)))

    out.parent.mkdir(parents=True, exist_ok=True); g.serialize(destination=out, format="turtle")

    lines = ["# Perception-evidence KG: what was left out", "",
             "Generated by `scripts/kg/published2rdf.py`; do not edit by hand.", "",
             f"Claims written: {written} ({', '.join(f'{k}: {v}' for k, v in by_type.items())}).",
             f"Rows awaiting a check: {len(held)}.", "", "## Studies examined and not curated", ""]
    out_studies = [(p, s) for p, s in sorted(studies.items(), key=lambda x: int(x[0])) if s["status"] in NOT_CURATED]
    lines += [f"- PMID:{p} ({s['first_author']} {s['year']}, {s['journal']}): {s['status']}"
              + (f". {s['note'].strip()}" if s.get("note", "").strip() else "")
              for p, s in out_studies] or ["None."]
    lines += ["", "## Rows awaiting a stamp", "",
              "These rows are in a sheet but not in the graph. A row is stamped by `make verify-published` "
              "when its printed cell is found in the full text, or by a person who compared it with the paper.", ""]
    last = None
    for name, r in held:
        if name != last:
            meta = studies[r.pmid]; last = name
            lines += ["", f"### `{name}` — PMID:{r.pmid}, {meta['first_author']} {meta['year']}, {meta['journal']}"
                      + (f", doi:{meta['doi']}" if meta.get("doi") else ""), ""]
            if meta.get("note", "").strip():
                lines += [f"**{meta['note'].strip()}**", ""]
        lines.append(f"- `{name}:{r.line}` — {r.locator}: {r.group_label}, {r.statistic} `{r.printed}`")
    if not held:
        lines.append("None.")
    gaps.parent.mkdir(parents=True, exist_ok=True); gaps.write_text("\n".join(lines) + "\n")
    return written, len(held)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", type=pathlib.Path, default=RAW)
    ap.add_argument("--out", type=pathlib.Path, default=KG / "perception.ttl")
    ap.add_argument("--gap-report", type=pathlib.Path, default=ROOT / "docs" / "kg" / "perception-gaps.md")
    args = ap.parse_args()
    try:
        written, held = convert(args.raw, args.out, args.gap_report)
    except SheetError as e:
        print(e, file=sys.stderr); return 1
    print(f"wrote {args.out}: {written} group result claims; {held} rows held back (see {args.gap_report})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
