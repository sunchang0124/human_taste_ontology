#!/usr/bin/env python3
"""Resolve ChemTastesDB's 145 reference codes to DOIs through Crossref.

ChemTastesDB cites by code (Acton1976) and gives the citation as free text; the
KG wants a resolvable IRI. A Crossref hit is accepted only when its title appears
verbatim (after lower-casing and stripping punctuation) inside the citation and
its year equals the year in the citation; everything else is `unmatched` and
stays a text citation. Chang may later flip a row to manual-ok/manual-reject
by hand; the converter honours those."""
from __future__ import annotations
import argparse, csv, json, pathlib, re, sys, time, urllib.parse, urllib.request
import openpyxl
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import RAW, SRC  # noqa: E402

# Crossref asks polite clients for a contact address. It is read from the
# environment (TASTEO_CONTACT_EMAIL) so that no address is stored in the repository;
# without it the request is anonymous.
import os  # noqa: E402
_CONTACT = os.environ.get("TASTEO_CONTACT_EMAIL", "").strip()
CROSSREF = ("https://api.crossref.org/works?rows=1"
            + (f"&mailto={urllib.parse.quote(_CONTACT)}" if _CONTACT else "")
            + "&query.bibliographic=")
USER_AGENT = "TasteO-kg/0.1" + (f" (mailto:{_CONTACT})" if _CONTACT else "")
COLUMNS = ["code", "citation", "doi", "matched_title", "year", "status"]


def ref_code(token: str) -> str:
    return token.strip().split("_", 1)[0].strip()


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def match(citation: str, item: dict) -> bool:
    titles = item.get("title") or []
    years = [p[0] for p in (item.get("issued") or {}).get("date-parts", []) if p]
    m = re.search(r"\((\d{4})\)", citation)
    if not titles or not years or not m:
        return False
    return _norm(titles[0]) in _norm(citation) and int(m.group(1)) == int(years[0])


def http_default(url, data=None, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.read().decode()


def read_references(xlsx: pathlib.Path) -> list[dict]:
    ws = openpyxl.load_workbook(xlsx, read_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True); next(it)
    return [{"code": str(r[0]).strip(), "citation": str(r[1]).strip()} for r in it if r and r[0]]


def resolve_all(rows: list[dict], http=http_default, sleep: float = 1.0) -> list[dict]:
    out = []
    for r in rows:
        status, body = http(CROSSREF + urllib.parse.quote(r["citation"]))
        items = (json.loads(body).get("message") or {}).get("items") or [] if status == 200 else []
        rec = {"code": r["code"], "citation": r["citation"], "doi": "", "matched_title": "", "year": "", "status": "unmatched"}
        if items and match(r["citation"], items[0]):
            it = items[0]
            rec.update(doi=it["DOI"], matched_title=it["title"][0], year=str(it["issued"]["date-parts"][0][0]), status="auto")
        out.append(rec); time.sleep(sleep)
    return out


def load_table(path: pathlib.Path = SRC / "chemtastes_references.tsv") -> list[dict]:
    with open(path) as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--xlsx", type=pathlib.Path, default=RAW / "ChemTastesDB_references.xlsx")
    ap.add_argument("--out", type=pathlib.Path, default=SRC / "chemtastes_references.tsv")
    a = ap.parse_args()
    existing = {r["code"]: r for r in load_table(a.out)} if a.out.exists() else {}
    rows = [r for r in read_references(a.xlsx) if r["code"] not in existing]
    resolved = resolve_all(rows)
    table = list(existing.values()) + resolved
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter="\t"); w.writeheader()
        for r in sorted(table, key=lambda r: r["code"]):
            w.writerow(r)
    auto = sum(1 for r in table if r["status"] == "auto")
    print(f"wrote {a.out}: {len(table)} references, {auto} matched automatically", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
