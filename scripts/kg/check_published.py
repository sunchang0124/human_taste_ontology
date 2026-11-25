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


_SUPER = {ord(c): "^" + str(i % 10) for i, c in enumerate("\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079"
                                                          "\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089")}


def normalise(text: str) -> str:
    text = text.translate(_SUPER)            # a superscript digit must not fold into the number before it
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u2212", "-").replace("\u2013", "-")
    return re.sub(r"\s+", " ", text).strip()


def occurrences(printed: str, text: str) -> int:
    """How often the normalised printed cell occurs in the normalised text, not
    counting places where it is a fragment of a longer number (57 in 0.579 or
    157) or has lost its sign (0.3 in -0.3)."""
    needle = normalise(printed)
    if not needle:
        return 0
    before = r"(?<![\d-])(?<!\d[.,])" if needle[0].isdigit() else ""
    after = r"(?![\d])(?![.,]\d)" if needle[-1].isdigit() else ""
    return len(re.findall(before + re.escape(needle) + after, normalise(text)))


def occurs(printed: str, text: str) -> bool:
    return occurrences(printed, text) >= 1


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


def _field_spans(line: str) -> list[tuple[int, int]]:
    """Start and end of each CSV field of one physical line, quotes included."""
    spans, start, quoted, i = [], 0, False, 0
    while i < len(line):
        ch = line[i]
        if ch == '"':
            if quoted and line[i + 1:i + 2] == '"':
                i += 1
            else:
                quoted = not quoted
        elif ch == "," and not quoted:
            spans.append((start, i)); start = i + 1
        i += 1
    spans.append((start, len(line)))
    return spans


def _stamp_line(line: str, stamp: str) -> str:
    """Write the stamp into the `checked` field and leave every other byte of the line as it is."""
    body = line.rstrip("\r\n"); ending = line[len(body):]
    spans = _field_spans(body)
    a, b = spans[COLUMNS.index("checked")]
    return body[:a] + stamp + body[b:] + ending


def check_sheet(path: pathlib.Path, text: str, today: str) -> tuple[int, list[str]]:
    rows = read_sheet(path, load_compounds())
    with open(path, newline="") as fh:
        lines = re.findall(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+$", fh.read())
    stamped, failures = 0, []
    for row in rows:
        if row.checked.startswith("human:"):
            continue
        found = occurrences(row.printed, text)
        where = f"{path.name}:{row.line}: "
        if row.checked:                      # a machine stamp is re-checked on every run
            if found != 1:
                failures.append(f"{where}stamped {row.checked} but printed cell '{row.printed}' "
                                + ("not found" if found == 0 else f"occurs {found} times") + " in the source text")
        elif found == 1:
            lines[row.line - 1] = _stamp_line(lines[row.line - 1], f"machine:{today}")
            stamped += 1
        elif found == 0:
            failures.append(f"{where}printed cell '{row.printed}' not found in the source text")
        else:
            failures.append(f"{where}printed cell '{row.printed}' occurs {found} times in the source text; "
                            f"add the row label so that it is found once")
    if stamped:
        with open(path, "w", newline="") as fh:
            fh.write("".join(lines))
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
