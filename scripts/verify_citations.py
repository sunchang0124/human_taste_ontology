#!/usr/bin/env python3
"""Resolve every PMID in the templates and the profile data against PubMed.

Ten of the eleven citations proposed during the v1 build were fabricated: real
identifiers pointing at unrelated papers (docs/findings.md section 4). This
script exists so that failure mode is caught by a command rather than by a
reader. It touches the network and is therefore excluded from `make test`.
"""
from __future__ import annotations
import json, pathlib, re, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PMID = re.compile(r"PMID:(\d+)")
ESUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"


def sources() -> list[pathlib.Path]:
    return sorted(list((ROOT / "src" / "templates").glob("*.tsv"))
                  + list((ROOT / "src" / "interactions").glob("*.tsv"))
                  + list((ROOT / "data" / "raw").glob("*.csv"))
                  + list((ROOT / "data" / "raw" / "published").glob("*.csv")))


def resolve(pmids: set[str]) -> dict[str, dict]:
    query = urllib.parse.urlencode({"db": "pubmed", "retmode": "json", "id": ",".join(sorted(pmids))})
    with urllib.request.urlopen(f"{ESUMMARY}?{query}", timeout=30) as response:
        return json.load(response).get("result", {})


def main(argv=None) -> int:
    import argparse, csv, datetime
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", action="store_true",
                    help="append every resolved PMID to docs/verified-citations.tsv")
    ap.add_argument("--extra", nargs="*", default=[], help="additional PMIDs to resolve")
    args = ap.parse_args(argv)
    found: dict[str, list[str]] = {}
    for path in sources():
        for pmid in PMID.findall(path.read_text()):
            found.setdefault(pmid, []).append(path.name)
    # The study registry and the coverage-study paper list hold bare numbers in a pmid column.
    for registry in (ROOT / "data" / "raw" / "published" / "studies.tsv", ROOT / "data" / "raw" / "coverage" / "papers.tsv"):
        if not registry.exists():
            continue
        with open(registry, newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                if row["pmid"].strip().isdigit():
                    found.setdefault(row["pmid"].strip(), []).append(registry.name)
    for pmid in args.extra:
        found.setdefault(pmid.replace("PMID:", ""), []).append("--extra")
    if not found:
        print("no PMIDs found"); return 0
    result = resolve(set(found))
    failures = 0
    records = {}
    for pmid in sorted(found):
        record = result.get(pmid)
        if not record or record.get("error"):
            print(f"UNRESOLVED  PMID:{pmid}  cited in {', '.join(found[pmid])}"); failures += 1; continue
        print(f"OK          PMID:{pmid}  {record.get('title', '')[:90]}")
        print(f"                        cited in {', '.join(found[pmid])}")
        records[pmid] = (record.get("title", ""), record.get("pubdate", "")[:4])
    if args.record:
        out = ROOT / "docs" / "verified-citations.tsv"
        existing = {}
        if out.exists():
            existing = {r["pmid"]: r for r in csv.DictReader(open(out), delimiter="\t")}
        today = datetime.date.today().isoformat()
        for pmid, (title, year) in records.items():
            existing[pmid] = {"pmid": pmid, "title": title, "year": year,
                              "verified_on": existing.get(pmid, {}).get("verified_on", today)}
        with open(out, "w") as fh:
            w = csv.DictWriter(fh, fieldnames=["pmid", "title", "year", "verified_on"], delimiter="\t")
            w.writeheader(); [w.writerow(r) for _, r in sorted(existing.items())]
        print(f"recorded {len(existing)} verified PMIDs in {out.relative_to(ROOT)}")
    print(f"\n{failures} unresolved of {len(found)}")
    print("Resolution is necessary, not sufficient: read each title above and "
          "confirm it supports the claim that cites it.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
