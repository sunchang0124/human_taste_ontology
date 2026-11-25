#!/usr/bin/env python3
"""Confirm every printed cell of the curation sheets against the fetched full text.

For each sheet whose study is served by the PMC BioC API, each row with an
empty `checked` column is looked up in the paper's text: if the `printed` cell
occurs there, the row is stamped `machine:<date>` in place; if not, it is
reported and left unstamped. Rows of papers BioC does not serve wait for a
person's `human:<initials>:<date>` stamp and are only counted here.

Touches the network, so it is not part of `make test`."""
from __future__ import annotations
import csv, datetime, io, json, pathlib, re, sys, time, unicodedata, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from published_sheet import COLUMNS, ROOT, load_compounds, load_studies, read_sheet, sheet_paths  # noqa: E402

BIOC = "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json/{}/unicode"
CACHE = ROOT / "tmp" / "published"


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("−", "-").replace("–", "-")
    return re.sub(r"\s+", " ", text).strip()


def occurs(printed: str, text: str) -> bool:
    """True when the normalised printed cell occurs in the normalised text and
    is not a fragment of a longer number (57 is not found in 0.579 or 157)."""
    needle = normalise(printed)
    if not needle:
        return False
    pattern = r"(?<![\d])(?<!\d[.,])" + re.escape(needle) + r"(?![\d])(?![.,]\d)"
    return re.search(pattern, normalise(text)) is not None


def source_text(pmcid: str, cache: pathlib.Path = CACHE) -> str:
    cache.mkdir(parents=True, exist_ok=True)
    f = cache / f"{pmcid}.json"
    if not f.exists():
        req = urllib.request.Request(BIOC.format(pmcid), headers={"User-Agent": "hto-check-published/1.0"})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(req, timeout=60) as response:
                    body = response.read()
                json.loads(body)
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt == 4:
                    raise
                time.sleep(10 * (attempt + 1))
        f.write_bytes(body)
    data = json.loads(f.read_text())
    collections = data if isinstance(data, list) else [data]
    return "\n".join(p.get("text", "") for c in collections for d in c["documents"] for p in d["passages"])


def _stamp_line(line: str, stamp: str) -> str:
    ending = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
    cells = next(csv.reader([line]))
    cells[COLUMNS.index("checked")] = stamp
    buf = io.StringIO(); csv.writer(buf, lineterminator="").writerow(cells)
    return buf.getvalue() + ending


def check_sheet(path: pathlib.Path, text: str, today: str) -> tuple[int, list[str]]:
    rows = read_sheet(path, load_compounds())
    lines = path.read_text().splitlines(keepends=True)
    stamped, failures = 0, []
    for row in rows:
        if row.checked:
            continue
        if occurs(row.printed, text):
            lines[row.line - 1] = _stamp_line(lines[row.line - 1], f"machine:{today}")
            stamped += 1
        else:
            failures.append(f"{path.name}:{row.line}: printed cell '{row.printed}' not found in the source text")
    if stamped:
        path.write_text("".join(lines))
    return stamped, failures


def check_all(paths, studies: dict[str, dict], today: str, fetch=source_text):
    """Returns (rows stamped, failures, {sheet name: rows awaiting a human stamp})."""
    stamped, failures, awaiting = 0, [], {}
    for path in paths:
        pmid = path.stem.removeprefix("pmid")
        study = studies.get(pmid)
        if study is None:
            failures.append(f"{path.name}: no row in studies.tsv for PMID {pmid}"); continue
        if study["access"] != "bioc":
            n = sum(1 for r in read_sheet(path, load_compounds()) if not r.checked)
            if n:
                awaiting[path.name] = n
            continue
        s, f = check_sheet(path, fetch(study["pmcid"]), today)
        stamped += s; failures += f
    return stamped, failures, awaiting


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    paths = [pathlib.Path(a) for a in args] or sheet_paths()
    stamped, failures, awaiting = check_all(paths, load_studies(), datetime.date.today().isoformat())
    for f in failures:
        print("FAIL  " + f)
    for name, n in sorted(awaiting.items()):
        print(f"WAIT  {name}: {n} rows await a human stamp")
    print(f"\n{stamped} rows stamped, {len(failures)} failures, {sum(awaiting.values())} awaiting a human check")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
