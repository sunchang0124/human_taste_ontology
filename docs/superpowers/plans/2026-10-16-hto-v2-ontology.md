# HTO v2 Ontology Implementation Plan (plan 1 of 4)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn HTO v1 into the v2 ontology the spec's §3 describes: a receptor layer, interaction rules as classes, reified tastant claims, an ECO/PROV-aligned evidence model, a bounded lexicon completion, zero punning, and a QC suite that proves it — all with the existing ROBOT-template pipeline.

**Architecture:** Editable source stays the ROBOT template TSVs under `src/templates/`; `make build` merges them with the OLS-built import module and reasons with ELK. Instance-level things (interaction observations, tastant claims, profiles) are generated into `data/rdf/*.ttl` by small rdflib scripts that share one helper module. Tests are pytest over the built `hto.owl` and over the converters' output; `make validate` runs the SPARQL competency questions.

**Tech Stack:** ROBOT 1.9.10 (Java 21 at `/opt/homebrew/opt/openjdk@21/bin/java`), Python 3.11 venv at `.venv/` (rdflib 7.6, pytest 9.1), GNU make, NCBI eutils + EBI OLS4 + HGNC REST for verification/imports (network only in marked steps).

**Spec:** `docs/superpowers/specs/2026-10-15-hto-v2-eswc-design.md` (§3 is what this plan implements; §4–§7 are plans 2–4).

## Global Constraints

- Every HTO term has `rdfs:label`, `IAO:0000115` definition, `IAO:0000119` definition source; `make report` must stay at **0 violations** (`src/report_profile.txt`).
- Every citation is a `PMID:` or `doi:` that was resolved and whose title was read; **no identifier from memory ships unverified** (spec §1, findings §4). Verification command is in Task 1 Step 2 and reused everywhere.
- IRIs stay `http://purl.obolibrary.org/obo/HTO_NNNNNNN` (deviation from spec §3.7 recorded in "Decisions" below). Instance data stays under `https://w3id.org/hto/data/`.
- ID blocks (new in v2, do not reuse old IDs): core additions `0000027–0000049`; lexicon additions `0000163–0000179`, `0000126–0000129` for candidate tastes; interaction effect classes `0000420–0000429`; claim classes `0000430–0000449`; receptor grouping classes `0000500–0000549`; v2 properties `0000600–0000649`.
- Obsolete, never delete: a retired term keeps its IRI, gets `owl:deprecated true` and the label prefix `obsolete `.
- Commands run from the repo root with `export PATH="/opt/homebrew/opt/openjdk@21/bin:$PATH"` and `source .venv/bin/activate` (Task 0 makes this automatic for `make` and pytest).
- Commit after every task with the message given; add `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>` as the last line.

## Decisions recorded while planning

- **D-P1 Receptors are HGNC genes.** OLS resolves "TAS2R38 (human)" to HGNC gene IRIs, and BitterDB/GtoPdb key on gene symbols. Import IRIs are `https://identifiers.org/hgnc/<id>`; `scripts/build_imports.py` gains an `hgnc` branch (HGNC REST). Proteins are out of scope.
- **D-P2 Keep OBO IRIs.** Spec §3.7 proposed moving to `https://w3id.org/hto/`. OBO Foundry registration (which Chang wants) requires `purl.obolibrary.org/obo/HTO_`; a mid-project rename would also break every script, test and query. The w3id is used for **docs and data** (`https://w3id.org/hto/` → GitHub Pages, `https://w3id.org/hto/data/` for instances), the DOI satisfies ESWC's persistent-identifier criterion, and the README states the PURL status. Plan 4 files the w3id and OBO requests.
- **D-P3 Interaction rules use `SC` restrictions, not `EC`.** ELK does not support nominals, and an equivalence axiom would make SPARQL dig through `owl:intersectionOf`. Observations are typed with the rule class explicitly; nothing needs classification.
- **D-P4 Observations live in instance data, not in `hto.owl`.** That is what removes the ChEBI punning and the "OBO drops individuals" problem in one move. The rule classes (the ontology's contribution) stay in the release.
- **D-P5 Effect vocabulary becomes two classes.** `HTO:0000420 suppression interaction`, `HTO:0000421 enhancement interaction` replace the individuals `HTO:0000231/232` and the property `HTO:0000089`, which are obsoleted.
- **D-P6 `group defined by status` becomes an annotation property** (IRI-valued) so phenotype groups can point at taster-status *classes* without punning; `group defined by diplotype` stays an object property but points at new diplotype *individuals*.

## File map

| Path | Responsibility | Task |
|---|---|---|
| `Makefile` | `JAVA`/`PYTHON` vars; new templates; `validate` runs new converters | 0, 3, 6 |
| `scripts/hto_common.py` | shared namespaces, CURIE helpers, comment-aware CSV reader, provenance writer | 2 |
| `scripts/build_imports.py` | adds `hgnc` fetcher | 1 |
| `src/external_terms.tsv` | +39 HGNC genes, SO:0000704, ECO×3, UO×2, CHEBI iron(2+) sulfate | 1, 5, 7 |
| `src/templates/receptors.tsv` | receptor grouping classes + HGNC genes parented under them | 1 |
| `src/templates/receptor_axioms.tsv` | quality → `detected by receptor` axioms, each with its citation | 1 |
| `src/templates/core.tsv` | diplotype parent, haplotype class, 9 individuals | 4 |
| `src/templates/properties.tsv` | v2 properties, obsoletes, widened domains | 3, 4, 5 |
| `src/templates/interactions.tsv` | rules as classes | 3 |
| `src/interactions/observations.tsv` | one row per cited study (not a ROBOT template) | 3 |
| `scripts/interactions2rdf.py` | observations → `data/rdf/interactions.ttl` | 3 |
| `src/templates/profiles.tsv` | effect classes, claim classes, group fixes | 3, 4, 5 |
| `src/templates/qualities.tsv` | per-annotation sources, lexicon additions | 6, 7 |
| `scripts/profile2rdf.py` | emits composition claims + PROV | 5 |
| `scripts/published2rdf.py` | PROV; unchanged shape | 5 |
| `mappings/hto-eco.sssom.tsv`, `scripts/mappings2rdf.py` | ECO bridge | 5 |
| `queries/cq12.rq`, `cq15.rq`, `cq16.rq`, `qc_orphan.rq`, `qc_punning.rq` | updated/new CQs and QC | 3, 8 |
| `tests/test_receptors.py`, `tests/test_interactions.py`, `tests/test_claims.py`, `tests/test_qc.py` | new tests | 1, 3, 5, 8 |
| `tests/test_profiles_ontology.py`, `tests/test_build.py`, `tests/test_queries.py` | updated expectations | 0, 3, 8 |
| `docs/findings.md`, `README.md`, `docs/interactions.md` | v2 documentation | 9 |

## Review Focus

Inputs the spec implies but no existing test exercises; each gets its test in the owning task.

1. **A receptor axiom whose citation was never resolved** (Task 1: `test_every_receptor_axiom_cites_a_pmid_in_the_verified_list`).
2. **An observation row naming a rule that does not exist, or a compound not imported** (Task 3: `test_unknown_rule_and_unimported_compound_are_rejected`).
3. **A food-composition row whose claim is emitted without provenance** (Task 5: `test_composition_claim_carries_prov_and_evidence`).
4. **A profile row with `explained_by` after rules became classes** — V7 must still check target quality (Task 3: `test_v7_still_checks_target_after_rules_became_classes`).
5. **An HTO IRI that is both a class and an individual sneaking back in** (Task 8: `test_no_class_individual_punning`).

---

### Task 0: Toolchain — one Java, one Python, tests green

**Files:**
- Modify: `Makefile:1-3`
- Modify: `tests/test_build.py:1-25`
- Create: `scripts/env.sh`

**Interfaces:**
- Produces: `make` honours `JAVA` and `PYTHON` env vars; tests call `java` through the same variable.

- [ ] **Step 1: Write the failing test** — append to `tests/test_build.py`:

```python
import os, shutil

def test_java_is_resolvable_for_the_suite():
    java = os.environ.get("JAVA") or shutil.which("java")
    assert java, "set JAVA=/path/to/java (see scripts/env.sh) or put java on PATH"
    r = run(java, "-version")
    assert r.returncode == 0
```

- [ ] **Step 2: Run it to see it fail**

Run: `.venv/bin/python -m pytest tests/test_build.py::test_java_is_resolvable_for_the_suite -q`
Expected: FAIL (no `java` on PATH).

- [ ] **Step 3: Create `scripts/env.sh`**

```bash
# Source me: `source scripts/env.sh`
export JAVA="${JAVA:-/opt/homebrew/opt/openjdk@21/bin/java}"
export PATH="$(dirname "$JAVA"):$PATH"
if [ -f .venv/bin/activate ]; then source .venv/bin/activate; fi
export PYTHON="${PYTHON:-$(command -v python3)}"
```

- [ ] **Step 4: Make the Makefile and tests use the variables** — replace the first three lines of `Makefile`:

```make
JAVA ?= java
PYTHON ?= python3
ROBOT = $(JAVA) -jar bin/robot.jar
PREFIX = --prefix "HTO: http://purl.obolibrary.org/obo/HTO_" --prefix "HGNC: https://identifiers.org/hgnc/"
```

and replace every `python3 ` in the Makefile recipes with `$(PYTHON) `. In `tests/test_build.py` change `run("java", ...)` to `run(os.environ.get("JAVA") or "java", ...)` and add at the top:

```python
import os, shutil
os.environ.setdefault("JAVA", shutil.which("java") or "/opt/homebrew/opt/openjdk@21/bin/java")
os.environ.setdefault("PYTHON", sys.executable)
```

- [ ] **Step 5: Run the whole suite**

Run: `source scripts/env.sh && make build && python -m pytest tests/ -q`
Expected: 68 passed, 1 deselected (the two previous `test_build` failures are gone).

- [ ] **Step 6: Commit**

```bash
git add Makefile scripts/env.sh tests/test_build.py
git commit -m "build: let JAVA and PYTHON be configured for make and pytest"
```

---

### Task 1: Receptor and transduction layer

**Files:**
- Modify: `scripts/build_imports.py` (add HGNC fetcher)
- Modify: `src/external_terms.tsv` (+40 rows)
- Create: `src/templates/receptors.tsv`, `src/templates/receptor_axioms.tsv`
- Modify: `Makefile` (explicit rules with `--input tmp/properties.owl`)
- Test: `tests/test_receptors.py`

**Interfaces:**
- Produces: classes `HTO:0000500`–`HTO:0000506`; HGNC gene IRIs `https://identifiers.org/hgnc/<id>` declared in the import module; `HTO:0000062 detected by receptor` axioms on qualities. Later tasks and KG1 reference genes by `HGNC:<id>` CURIE.

- [ ] **Step 1: Write the failing tests** — `tests/test_receptors.py`:

```python
"""Receptor layer: grouping classes, imported HGNC genes, quality->receptor axioms."""
import csv, pathlib, re
import rdflib
from rdflib.namespace import OWL, RDF, RDFS

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"
HGNC = "https://identifiers.org/hgnc/"
DEF_SOURCE = rdflib.URIRef("http://purl.obolibrary.org/obo/IAO_0000119")

TAS2R = {9584, 14909, 14910, 14911, 14912, 14913, 14915, 14917, 14918, 14919, 14920,
         14921, 19108, 19109, 19112, 19113, 18886, 18885, 18883, 18888, 18875, 18876,
         18877, 18882, 20639}          # the 25 functional human TAS2R genes
OTHER = {14448, 14905, 15661,          # TAS1R1/2/3
         19656,                         # OTOP1
         10599, 10600, 10602,           # SCNN1A/B/G
         1514, 1663, 19061,             # CASR, CD36, FFAR4
         12716, 497, 17961, 1375}       # TRPV1, TRPA1, TRPM8, CA4

def graph():
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml"); return g

def test_grouping_classes_exist_with_labels():
    g = graph()
    for local, label in {"0000500": "taste receptor gene",
                         "0000501": "bitter taste receptor gene",
                         "0000502": "sweet and umami taste receptor gene",
                         "0000503": "sour taste receptor gene",
                         "0000504": "salt taste receptor gene",
                         "0000505": "candidate taste receptor gene",
                         "0000506": "chemesthetic sensor gene"}.items():
        assert (rdflib.URIRef(HTO + local), RDFS.label, rdflib.Literal(label)) in g, local

def test_every_receptor_gene_is_imported_and_parented():
    g = graph()
    for hid in TAS2R | OTHER:
        gene = rdflib.URIRef(HGNC + str(hid))
        assert (gene, RDFS.label, None) in g, f"HGNC:{hid} not imported"
        parents = set(g.objects(gene, RDFS.subClassOf))
        assert any(str(p).startswith(HTO + "00005") for p in parents), f"HGNC:{hid} not grouped"
    for hid in TAS2R:
        assert (rdflib.URIRef(HGNC + str(hid)), RDFS.subClassOf, rdflib.URIRef(HTO + "0000501")) in g

def detected_by(g):
    found = {}
    for q, r in g.subject_objects(RDFS.subClassOf):
        if (r, OWL.onProperty, rdflib.URIRef(HTO + "0000062")) in g:
            for v in g.objects(r, OWL.someValuesFrom):
                found.setdefault(str(q), set()).add(str(v))
    return found

def test_basic_tastes_name_their_receptors():
    found = detected_by(graph())
    assert found[HTO + "0000111"] == {HGNC + "14905", HGNC + "15661"}      # sweetness: TAS1R2, TAS1R3
    assert found[HTO + "0000115"] == {HGNC + "14448", HGNC + "15661"}      # umami: TAS1R1, TAS1R3
    assert found[HTO + "0000112"] == {HGNC + "19656"}                      # sourness: OTOP1
    assert found[HTO + "0000114"] == {HTO + "0000501"}                     # bitterness: the TAS2R family
    assert found[HTO + "0000131"] == {HGNC + "9584"}                       # thiourea bitterness: TAS2R38

def test_every_receptor_axiom_cites_a_pmid_in_the_verified_list():
    """Review focus 1. The TSV is the source of truth for citations; every row
    must carry a PMID, and that PMID must appear in docs/verified-citations.tsv,
    which only `scripts/verify_citations.py --record` writes."""
    verified = {r["pmid"] for r in csv.DictReader(
        open(ROOT / "docs" / "verified-citations.tsv"), delimiter="\t")}
    rows = list(csv.DictReader(open(ROOT / "src" / "templates" / "receptor_axioms.tsv"),
                               delimiter="\t"))[1:]
    assert rows
    for row in rows:
        m = re.fullmatch(r"PMID:(\d+)", row["citation"].strip())
        assert m, f"{row['ID']} -> {row['receptor']}: citation {row['citation']!r} is not a PMID"
        assert m.group(1) in verified, f"PMID:{m.group(1)} is not in docs/verified-citations.tsv"
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m pytest tests/test_receptors.py -q`
Expected: 4 failures (classes missing, file missing).

- [ ] **Step 3: Extend `scripts/verify_citations.py` with `--record`** — it already resolves PMIDs; add a mode that writes `docs/verified-citations.tsv` (`pmid	title	year	verified_on`) for every PMID it resolved, merging with existing rows. Replace `main()` with:

```python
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
```

Also change `sources()` to include `src/interactions/*.tsv` and `data/raw/published/*.csv`:

```python
def sources() -> list[pathlib.Path]:
    return sorted(list((ROOT / "src" / "templates").glob("*.tsv"))
                  + list((ROOT / "src" / "interactions").glob("*.tsv"))
                  + list((ROOT / "data" / "raw").glob("*.csv"))
                  + list((ROOT / "data" / "raw" / "published").glob("*.csv")))
```

- [ ] **Step 4: Record the receptor citations (network)** — these 15 were resolved on 2026-10-16 and their titles read (listed here so the executor can re-check): 11509186 Nelson 2001 *Mammalian sweet taste receptors*; 11894099 Nelson 2002 *An amino-acid taste receptor*; 29371428 Tu 2018 *…proton-selective ion channels*; 31543453 Teng 2019 *…Require the Proton Channel Otop1*; 10761935 Chandrashekar 2000 *T2Rs function as bitter taste receptors*; 20022913 Meyerhof 2010 *The molecular receptive ranges of human TAS2R*; 12595690 Kim 2003 *Positional cloning…phenylthiocarbamide*; 20107438 Chandrashekar 2010 *…sodium taste in mice*; 19892707 Ohsu 2010 *…calcium-sensing receptor in human taste perception*; 22210925 Pepino 2012 *…CD36…oral sensitivity to fat*; 9349813 Caterina 1997 *The capsaicin receptor*; 11882888 McKemy 2002 *Identification of a cold receptor*; 11893340 Peier 2002 *A TRP channel that senses cold stimuli and menthol*; 19833970 Chandrashekar 2009 *The taste of carbonation*; 14712238 Jordt 2004 *Mustard oils…ANKTM1*.

Run: `python scripts/verify_citations.py --record --extra 11509186 11894099 29371428 31543453 10761935 20022913 20107438 19892707 22210925 9349813 11882888 11893340 19833970 14712238`
Expected: every line `OK`, `recorded N verified PMIDs in docs/verified-citations.tsv`.

- [ ] **Step 5: Add the HGNC fetcher to `scripts/build_imports.py`** — replace `iri_for` and `fetch_term` with:

```python
HGNC_REST = "https://rest.genenames.org/fetch/hgnc_id/{hid}"
IDENTIFIERS = "https://identifiers.org/{prefix}/{local}"


def iri_for(curie: str) -> str:
    prefix, local = curie.split(":", 1)
    if prefix == "HGNC":
        return IDENTIFIERS.format(prefix="hgnc", local=local)
    return f"http://purl.obolibrary.org/obo/{prefix}_{local}"


def _get_json(url: str, accept: str = "application/json") -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "HTO-build", "Accept": accept})
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def fetch_hgnc(curie: str) -> dict:
    """{'iri','label','definition'} for a human gene, from the HGNC REST API.
    label = approved symbol; definition = approved name, so `robot report`'s
    missing_definition rule is satisfied for a term HTO parents."""
    hid = curie.split(":", 1)[1]
    docs = _get_json(HGNC_REST.format(hid=hid)).get("response", {}).get("docs", [])
    if not docs:
        raise LookupError(f"{curie} not found at HGNC")
    d = docs[0]
    return {"iri": iri_for(curie), "label": d["symbol"],
            "definition": f"Human gene {d['name']} ({d['hgnc_id']}; {d.get('locus_type', '')})."}


def fetch_term(ontology: str, curie: str) -> dict:
    if ontology == "hgnc":
        return fetch_hgnc(curie)
    iri = iri_for(curie)
    url = OLS.format(ont=ontology, iri=urllib.parse.quote(iri, safe=""))
    data = _get_json(url)
    terms = data.get("_embedded", {}).get("terms", [])
    if not terms:
        raise LookupError(f"{curie} not found in {ontology}")
    t = terms[0]
    desc = t.get("description") or []
    return {"iri": iri, "label": t["label"], "definition": desc[0] if desc else None}
```

- [ ] **Step 6: Add the external terms** — append to `src/external_terms.tsv` (tab-separated):

```
SO:0000704	so	gene, parent of taste receptor gene
HGNC:14909	hgnc	TAS2R1
HGNC:14910	hgnc	TAS2R3
HGNC:14911	hgnc	TAS2R4
HGNC:14912	hgnc	TAS2R5
HGNC:14913	hgnc	TAS2R7
HGNC:14915	hgnc	TAS2R8
HGNC:14917	hgnc	TAS2R9
HGNC:14918	hgnc	TAS2R10
HGNC:14919	hgnc	TAS2R13
HGNC:14920	hgnc	TAS2R14
HGNC:14921	hgnc	TAS2R16
HGNC:19108	hgnc	TAS2R19
HGNC:19109	hgnc	TAS2R20
HGNC:19112	hgnc	TAS2R30
HGNC:19113	hgnc	TAS2R31
HGNC:9584	hgnc	TAS2R38, PROP/PTC receptor
HGNC:18886	hgnc	TAS2R39
HGNC:18885	hgnc	TAS2R40
HGNC:18883	hgnc	TAS2R41
HGNC:18888	hgnc	TAS2R42
HGNC:18875	hgnc	TAS2R43
HGNC:18876	hgnc	TAS2R45
HGNC:18877	hgnc	TAS2R46
HGNC:18882	hgnc	TAS2R50
HGNC:20639	hgnc	TAS2R60
HGNC:14448	hgnc	TAS1R1, umami receptor subunit
HGNC:14905	hgnc	TAS1R2, sweet receptor subunit
HGNC:15661	hgnc	TAS1R3, shared sweet/umami subunit
HGNC:19656	hgnc	OTOP1, sour proton channel
HGNC:10599	hgnc	SCNN1A, ENaC alpha (salt, contested in humans)
HGNC:10600	hgnc	SCNN1B, ENaC beta
HGNC:10602	hgnc	SCNN1G, ENaC gamma
HGNC:1514	hgnc	CASR, kokumi candidate receptor
HGNC:1663	hgnc	CD36, fat taste candidate
HGNC:19061	hgnc	FFAR4 (GPR120), fat taste candidate
HGNC:12716	hgnc	TRPV1, capsaicin/heat
HGNC:497	hgnc	TRPA1, allyl isothiocyanate
HGNC:17961	hgnc	TRPM8, menthol/cold
HGNC:1375	hgnc	CA4, carbonation
```

Run (network): `python scripts/build_imports.py` → Expected: `wrote src/imports/hto_imports.ttl (97 terms)`; check `grep -c identifiers.org/hgnc src/imports/hto_imports.ttl` prints `39`.

- [ ] **Step 7: Create `src/templates/receptors.tsv`** (tab-separated; the HGNC rows have no LABEL — the import carries it):

```
ID	LABEL	TYPE	SC %	A IAO:0000115	A IAO:0000119	A rdfs:comment
ID	LABEL	TYPE	SC %	A IAO:0000115	A IAO:0000119	A rdfs:comment
HTO:0000500	taste receptor gene	owl:Class	SO:0000704	A human gene whose product is established or proposed to transduce a perceptual taste quality or a chemesthetic quality in the oral cavity.	HTO:0000000	Grouping class. Members are HGNC genes imported by identifier; HTO asserts only their membership here, never their definition.
HTO:0000501	bitter taste receptor gene	owl:Class	HTO:0000500	A taste receptor gene of the TAS2R family, whose products are G protein-coupled receptors that transduce bitterness.	PMID:10761935	The 25 functional human TAS2R genes; pseudogenes are not imported.
HTO:0000502	sweet and umami taste receptor gene	owl:Class	HTO:0000500	A taste receptor gene of the TAS1R family, whose products heterodimerise as TAS1R2+TAS1R3 for sweetness and TAS1R1+TAS1R3 for umami.	PMID:11509186	
HTO:0000503	sour taste receptor gene	owl:Class	HTO:0000500	A taste receptor gene whose product is the proton channel that transduces sourness.	PMID:29371428	
HTO:0000504	salt taste receptor gene	owl:Class	HTO:0000500	A taste receptor gene encoding a subunit of the epithelial sodium channel, implicated in amiloride-sensitive salt taste.	PMID:20107438	The evidence is from mouse; a substantial part of human salt taste is amiloride-insensitive, so this membership is contested for humans (see HTO:0000113).
HTO:0000505	candidate taste receptor gene	owl:Class	HTO:0000500	A gene proposed to transduce a candidate taste quality, for which receptor evidence remains contested.	HTO:0000000	
HTO:0000506	chemesthetic sensor gene	owl:Class	HTO:0000500	A gene whose product transduces a chemesthetic quality through trigeminal afferents rather than through taste receptor cells, or that enables a taste-cell response to a chemesthetic stimulus.	HTO:0000000	CA4 is included: it converts CO2 on sour-sensing taste cells (PMID:19833970) and is not a trigeminal receptor.
HGNC:14909		owl:Class	HTO:0000501			
HGNC:14910		owl:Class	HTO:0000501			
HGNC:14911		owl:Class	HTO:0000501			
HGNC:14912		owl:Class	HTO:0000501			
HGNC:14913		owl:Class	HTO:0000501			
HGNC:14915		owl:Class	HTO:0000501			
HGNC:14917		owl:Class	HTO:0000501			
HGNC:14918		owl:Class	HTO:0000501			
HGNC:14919		owl:Class	HTO:0000501			
HGNC:14920		owl:Class	HTO:0000501			
HGNC:14921		owl:Class	HTO:0000501			
HGNC:19108		owl:Class	HTO:0000501			
HGNC:19109		owl:Class	HTO:0000501			
HGNC:19112		owl:Class	HTO:0000501			
HGNC:19113		owl:Class	HTO:0000501			
HGNC:9584		owl:Class	HTO:0000501			
HGNC:18886		owl:Class	HTO:0000501			
HGNC:18885		owl:Class	HTO:0000501			
HGNC:18883		owl:Class	HTO:0000501			
HGNC:18888		owl:Class	HTO:0000501			
HGNC:18875		owl:Class	HTO:0000501			
HGNC:18876		owl:Class	HTO:0000501			
HGNC:18877		owl:Class	HTO:0000501			
HGNC:18882		owl:Class	HTO:0000501			
HGNC:20639		owl:Class	HTO:0000501			
HGNC:14448		owl:Class	HTO:0000502			
HGNC:14905		owl:Class	HTO:0000502			
HGNC:15661		owl:Class	HTO:0000502			
HGNC:19656		owl:Class	HTO:0000503			
HGNC:10599		owl:Class	HTO:0000504			
HGNC:10600		owl:Class	HTO:0000504			
HGNC:10602		owl:Class	HTO:0000504			
HGNC:1514		owl:Class	HTO:0000505			
HGNC:1663		owl:Class	HTO:0000505			
HGNC:19061		owl:Class	HTO:0000505			
HGNC:12716		owl:Class	HTO:0000506			
HGNC:497		owl:Class	HTO:0000506			
HGNC:17961		owl:Class	HTO:0000506			
HGNC:1375		owl:Class	HTO:0000506			
```

- [ ] **Step 8: Create `src/templates/receptor_axioms.tsv`** — one row per (quality, receptor); the `receptor` column is plain (ignored by ROBOT, read by tests); `>A` annotates the subclass axiom:

```
ID	TYPE	receptor	SC HTO:0000062 some %	>A IAO:0000119	>A rdfs:comment	citation
ID	TYPE	receptor	SC HTO:0000062 some %	>A IAO:0000119	>A rdfs:comment	
HTO:0000111	owl:Class	HGNC:14905	HGNC:14905	PMID:11509186	TAS1R2 with TAS1R3 forms the sweet receptor.	PMID:11509186
HTO:0000111	owl:Class	HGNC:15661	HGNC:15661	PMID:11509186	Shared subunit of the sweet and umami receptors.	PMID:11509186
HTO:0000115	owl:Class	HGNC:14448	HGNC:14448	PMID:11894099	TAS1R1 with TAS1R3 forms the umami (L-amino-acid) receptor.	PMID:11894099
HTO:0000115	owl:Class	HGNC:15661	HGNC:15661	PMID:11894099	Shared subunit of the sweet and umami receptors.	PMID:11894099
HTO:0000112	owl:Class	HGNC:19656	HGNC:19656	PMID:29371428	OTOP1 is the proton channel of sour taste cells; PMID:31543453 shows sour responses require it.	PMID:29371428
HTO:0000114	owl:Class	HTO:0000501	HTO:0000501	PMID:10761935	Bitterness is detected by the TAS2R family as a whole; which TAS2R detects which compound is a claim about the compound, not the quality, and lives in the tastant KG (PMID:20022913).	PMID:10761935
HTO:0000131	owl:Class	HGNC:9584	HGNC:9584	PMID:12595690	TAS2R38 is the locus for phenylthiocarbamide and propylthiouracil sensitivity.	PMID:12595690
HTO:0000113	owl:Class	HTO:0000504	HTO:0000504	PMID:20107438	Mouse evidence for ENaC in sodium taste; the human role is contested (see HTO:0000113's definition).	PMID:20107438
HTO:0000122	owl:Class	HGNC:1514	HGNC:1514	PMID:19892707	Gamma-glutamyl peptides act on CaSR; kokumi remains a candidate taste.	PMID:19892707
HTO:0000121	owl:Class	HGNC:1663	HGNC:1663	PMID:22210925	CD36 variation affects oral fat sensitivity; fattiness remains a candidate taste.	PMID:22210925
HTO:0000142	owl:Class	HGNC:12716	HGNC:12716	PMID:9349813	Capsaicin activates TRPV1.	PMID:9349813
HTO:0000142	owl:Class	HGNC:497	HGNC:497	PMID:14712238	Allyl isothiocyanate (mustard oil) activates TRPA1.	PMID:14712238
HTO:0000143	owl:Class	HGNC:17961	HGNC:17961	PMID:11882888	Menthol and cold activate TRPM8 (also PMID:11893340).	PMID:11882888
HTO:0000145	owl:Class	HGNC:1375	HGNC:1375	PMID:19833970	Carbonic anhydrase 4 on sour cells converts CO2; the trigeminal route is separate.	PMID:19833970
```

- [ ] **Step 9: Wire the templates into the Makefile** — both reference `HTO:0000062` and need property typing; add after the `tmp/qualities.owl` rule:

```make
tmp/receptors.owl: src/templates/receptors.tsv tmp/properties.owl | tmp
	$(ROBOT) template --input tmp/properties.owl --template $< $(PREFIX) --output $@

tmp/receptor_axioms.owl: src/templates/receptor_axioms.tsv tmp/properties.owl | tmp
	$(ROBOT) template --input tmp/properties.owl --template $< $(PREFIX) --output $@
```

Run: `make build`. Expected: builds; if ROBOT rejects the `>A` column after a logical column, change the two `>A` headers to `A rdfs:comment` on the quality (one combined comment "detected by HGNC:… per PMID:…") and note it in `docs/findings.md` §8 — do not drop the citation.

- [ ] **Step 10: Run the tests and QC**

Run: `python -m pytest tests/test_receptors.py -q && make report`
Expected: 4 passed; `No violations found.`

- [ ] **Step 11: Commit**

```bash
git add scripts/build_imports.py scripts/verify_citations.py src/external_terms.tsv src/imports/hto_imports.ttl src/templates/receptors.tsv src/templates/receptor_axioms.tsv docs/verified-citations.tsv Makefile tests/test_receptors.py hto.owl hto.obo hto.json
git commit -m "feat: receptor and transduction layer — 39 HGNC genes grouped, 14 cited quality->receptor axioms"
```

---

### Task 2: Shared converter helpers (`scripts/hto_common.py`)

**Files:**
- Create: `scripts/hto_common.py`
- Test: `tests/test_common.py`

**Interfaces:**
- Produces (used by Tasks 3 and 5):
  - `OBO`, `EX`, `PROV`, `DCTERMS` rdflib Namespaces; `hto(local) -> URIRef`; `curie_to_iri(curie) -> URIRef` (handles `HTO:`, OBO prefixes, `HGNC:`).
  - `sheet_rows(handle) -> (fieldnames, iterator[(line_no, row)])` (moved verbatim from `profile2rdf.py`).
  - `source_iri(source: str) -> URIRef | None` — `PMID:123` → `https://identifiers.org/pubmed:123`; `doi:10.x/y` → `https://doi.org/10.x/y`; else `None`.
  - `EVIDENCE: dict[str, str]` label → local id (`literature` → `0000241` …).
  - `add_provenance(g, node, source: str, evidence_local: str, curator: URIRef | None) -> None` — adds `HTO:0000093` literal, `HTO:0000094`, and when `source_iri` is not None also `prov:wasDerivedFrom`, `dcterms:source`; `prov:wasAttributedTo` when curator given.
  - `load_curator() -> URIRef | None` — reads `src/curators.tsv` (`name	orcid`), returns `https://orcid.org/<orcid>` of the first row.

- [ ] **Step 1: Write the failing tests** — `tests/test_common.py`:

```python
import pathlib, sys
import rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import hto_common as hc  # noqa: E402

def test_source_iri_forms():
    assert str(hc.source_iri("PMID:25381313")) == "https://identifiers.org/pubmed:25381313"
    assert str(hc.source_iri("doi:10.3390/nu15102415")) == "https://doi.org/10.3390/nu15102415"
    assert hc.source_iri("C. Sun 2026-09-18") is None

def test_curie_to_iri_handles_hgnc_and_obo():
    assert str(hc.curie_to_iri("HGNC:9584")) == "https://identifiers.org/hgnc/9584"
    assert str(hc.curie_to_iri("CHEBI:17992")) == "http://purl.obolibrary.org/obo/CHEBI_17992"

def test_add_provenance_writes_prov_only_for_resolvable_sources():
    g = rdflib.Graph(); n = rdflib.URIRef("urn:x")
    hc.add_provenance(g, n, "PMID:1", "0000241", rdflib.URIRef("https://orcid.org/0000-0000-0000-0000"))
    assert (n, hc.PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:1")) in g
    assert (n, hc.PROV.wasAttributedTo, None) in g
    g2 = rdflib.Graph(); hc.add_provenance(g2, n, "someone said so", "0000243", None)
    assert (n, hc.PROV.wasDerivedFrom, None) not in g2
    assert (n, hc.hto("0000093"), rdflib.Literal("someone said so")) in g2
```

- [ ] **Step 2: Run to see them fail** — `python -m pytest tests/test_common.py -q` → ImportError.

- [ ] **Step 3: Write `scripts/hto_common.py`**

```python
"""Shared pieces for every HTO converter: namespaces, CURIE resolution, the
comment-aware sheet reader, and the one function that writes provenance so
every reified claim carries it the same way."""
from __future__ import annotations
import csv, pathlib, re
from rdflib import Graph, Literal, Namespace, URIRef

ROOT = pathlib.Path(__file__).resolve().parent.parent
OBO = Namespace("http://purl.obolibrary.org/obo/")
EX = Namespace("https://w3id.org/hto/data/")
PROV = Namespace("http://www.w3.org/ns/prov#")
DCTERMS = Namespace("http://purl.org/dc/terms/")
IDENTIFIERS = "https://identifiers.org/"

EVIDENCE = {"literature": "0000241", "panel data": "0000242",
            "expert assertion": "0000243", "personal tasting": "0000244"}
PMID_RE = re.compile(r"^PMID:(\d+)$")
DOI_RE = re.compile(r"^doi:(10\.\d{4,9}/\S+)$", re.IGNORECASE)


def hto(local: str) -> URIRef:
    return OBO[f"HTO_{local}"]


def curie_to_iri(curie: str) -> URIRef:
    prefix, local = curie.strip().split(":", 1)
    if prefix.upper() == "HGNC":
        return URIRef(f"{IDENTIFIERS}hgnc/{local}")
    return OBO[f"{prefix}_{local}"]


def source_iri(source: str) -> URIRef | None:
    m = PMID_RE.match(source.strip())
    if m:
        return URIRef(f"{IDENTIFIERS}pubmed:{m.group(1)}")
    m = DOI_RE.match(source.strip())
    if m:
        return URIRef(f"https://doi.org/{m.group(1)}")
    return None


def load_curator() -> URIRef | None:
    path = ROOT / "src" / "curators.tsv"
    if not path.exists():
        return None
    rows = list(csv.DictReader(open(path), delimiter="\t"))
    return URIRef(f"https://orcid.org/{rows[0]['orcid']}") if rows else None


def add_provenance(g: Graph, node: URIRef, source: str, evidence_local: str,
                   curator: URIRef | None) -> None:
    g.add((node, hto("0000093"), Literal(source)))
    g.add((node, hto("0000094"), hto(evidence_local)))
    iri = source_iri(source)
    if iri is not None:
        g.add((node, PROV.wasDerivedFrom, iri))
        g.add((node, DCTERMS.source, iri))
    if curator is not None:
        g.add((node, PROV.wasAttributedTo, curator))


def bind_all(g: Graph) -> None:
    g.bind("obo", OBO); g.bind("ex", EX); g.bind("prov", PROV); g.bind("dcterms", DCTERMS)


class _CommentStrippingReader:
    """Feed csv.DictReader while remembering where each record really began,
    so error messages name the physical line a person sees in their editor."""

    def __init__(self, handle):
        self._handle = handle
        self._pending: list[int] = []

    def __iter__(self):
        for number, line in enumerate(self._handle, start=1):
            if line.lstrip().startswith("#"):
                continue
            self._pending.append(number)
            yield line

    def take(self) -> int:
        number = self._pending[0] if self._pending else 0
        self._pending.clear()
        return number


def sheet_rows(handle):
    """Return (fieldnames, iterator of (physical line number, row dict))."""
    tracker = _CommentStrippingReader(handle)
    reader = csv.DictReader(tracker)
    fieldnames = list(reader.fieldnames or ())
    tracker.take()

    def rows():
        for row in reader:
            yield tracker.take(), row

    return fieldnames, rows()


def template_rows(name: str) -> list[dict]:
    path = ROOT / "src" / "templates" / name
    if not path.exists():
        return []
    with open(path) as fh:
        return list(csv.DictReader(fh, delimiter="\t"))[1:]
```

Create `src/curators.tsv`:

```
name	orcid
Chang Sun	0000-0000-0000-0000
```

(Placeholder ORCID; replace with Chang's real ORCID before release — also in `mappings/*.sssom.tsv` `creator_id`.)

- [ ] **Step 4: Run tests** — `python -m pytest tests/test_common.py -q` → 3 passed.

- [ ] **Step 5: Commit**

```bash
git add scripts/hto_common.py src/curators.tsv tests/test_common.py
git commit -m "feat: shared converter helpers with PROV-O provenance writer"
```

---

### Task 3: Interaction rules become classes; observations become instance data

**Files:**
- Modify: `src/templates/interactions.tsv` (rewrite), `src/templates/profiles.tsv` (obsolete 0000230–232; add 0000420/421), `src/templates/properties.tsv` (obsolete 0000089)
- Create: `src/interactions/observations.tsv`, `scripts/interactions2rdf.py`
- Modify: `scripts/interactions_md.py`, `scripts/profile2rdf.py` (V7 source), `queries/cq12.rq`, `Makefile` (validate), `tests/test_profiles_ontology.py`
- Test: `tests/test_interactions.py`

**Interfaces:**
- Consumes: `hto_common` (Task 2).
- Produces: rule classes `HTO:0000411`–`0000419` ⊑ `HTO:0000420`/`0000421` ⊑ `HTO:0000410`, each with `SC HTO:0000087 some <agent>` and `SC HTO:0000088 some <target>`; `data/rdf/interactions.ttl` with observation individuals `ex:interaction/<obs_id>` typed by a rule class, `HTO:0000090` → compound IRIs, `HTO:0000095` condition literal, provenance via `add_provenance`.
- `interactions2rdf.convert(observations_tsv, out_path) -> int` raises `ObservationError` listing every bad row.

- [ ] **Step 1: Write the failing tests** — `tests/test_interactions.py`:

```python
import csv, pathlib, subprocess, sys
import rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
HTO = "http://purl.obolibrary.org/obo/HTO_"
def T(l): return rdflib.URIRef(HTO + l)

def graph():
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml"); return g

def restrictions(g, cls, prop):
    out = set()
    for r in g.objects(cls, RDFS.subClassOf):
        if (r, OWL.onProperty, T(prop)) in g:
            out |= set(g.objects(r, OWL.someValuesFrom))
    return out

def test_rules_are_classes_with_agent_and_target_restrictions():
    g = graph()
    assert (T("0000411"), RDF.type, OWL.Class) in g
    assert (T("0000411"), RDFS.subClassOf, T("0000420")) in g        # suppression interaction
    assert restrictions(g, T("0000411"), "0000087") == {T("0000111")}  # agent sweetness
    assert restrictions(g, T("0000411"), "0000088") == {T("0000114")}  # target bitterness
    assert (T("0000419"), RDFS.subClassOf, T("0000421")) in g        # enhancement interaction
    assert (T("0000420"), RDFS.subClassOf, T("0000410")) in g

def test_no_rule_is_a_named_individual_in_the_release():
    g = graph()
    assert not [s for s in g.subjects(RDF.type, OWL.NamedIndividual)
                if str(s).startswith(HTO + "00004")]

def test_effect_vocabulary_is_obsoleted_not_deleted():
    g = graph()
    for l in ("0000230", "0000231", "0000232"):
        assert (T(l), OWL.deprecated, rdflib.Literal(True)) in g
        assert str(next(g.objects(T(l), RDFS.label))).startswith("obsolete ")

def run_obs(tmp_path, text):
    tsv = tmp_path / "obs.tsv"; tsv.write_text(text)
    out = tmp_path / "interactions.ttl"
    r = subprocess.run([sys.executable, "scripts/interactions2rdf.py", str(tsv), str(out)],
                       cwd=ROOT, capture_output=True, text=True)
    return r, out

HEADER = "observation_id\trule\tdemonstrated_with\tcondition\tsource_type\tcitation\n"

def test_shipped_observations_convert_one_per_row(tmp_path):
    rows = list(csv.DictReader(open(ROOT / "src/interactions/observations.tsv"), delimiter="\t"))
    r = subprocess.run([sys.executable, "scripts/interactions2rdf.py",
                        "src/interactions/observations.tsv", str(tmp_path / "i.ttl")],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    g = rdflib.Graph(); g.parse(tmp_path / "i.ttl", format="turtle")
    typed = [s for s, o in g.subject_objects(RDF.type) if str(o).startswith(HTO + "00004")]
    assert len(typed) == len(rows) >= 9
    for s in typed:
        assert (s, T("0000090"), None) in g and (s, T("0000095"), None) in g
        assert (s, rdflib.URIRef("http://www.w3.org/ns/prov#wasDerivedFrom"), None) in g

def test_unknown_rule_and_unimported_compound_are_rejected(tmp_path):
    """Review focus 2."""
    r, out = run_obs(tmp_path, HEADER + "x\tHTO:0000499\tCHEBI:17992|CHEBI:15854\tc\tliterature\tPMID:1\n")
    assert r.returncode == 1 and "HTO:0000499" in r.stderr and not out.exists()
    r, out = run_obs(tmp_path, HEADER + "x\tHTO:0000411\tCHEBI:17992|CHEBI:99999999\tc\tliterature\tPMID:1\n")
    assert r.returncode == 1 and "CHEBI:99999999" in r.stderr and not out.exists()

def test_v7_still_checks_target_after_rules_became_classes(tmp_path):
    """Review focus 4: explained_by must still be checked against the rule's target."""
    sheet = ("food_id,food_label,quality,level,phase,taster_group,source_type,source,explained_by\n"
             ",iyokan juice,sourness,slight,,,personal tasting,C. Sun,HTO:0000411\n")
    p = tmp_path / "p.csv"; p.write_text(sheet)
    r = subprocess.run([sys.executable, "scripts/profile2rdf.py", str(p), str(tmp_path / "p.ttl"),
                        "--gap-report", str(tmp_path / "g.md")], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 1 and "targets HTO:0000114" in r.stderr
```

- [ ] **Step 2: Run to see them fail** — `python -m pytest tests/test_interactions.py -q` → failures/errors.

- [ ] **Step 3: Rewrite `src/templates/interactions.tsv`** — keep plain `agent`/`target`/`effect` columns (blank template string → ignored by ROBOT, read by scripts), add the logical columns:

```
ID	LABEL	TYPE	SC %	agent	target	effect	SC HTO:0000087 some %	SC HTO:0000088 some %	A IAO:0000115	A IAO:0000119
ID	LABEL	TYPE	SC %				SC HTO:0000087 some %	SC HTO:0000088 some %	A IAO:0000115	A IAO:0000119
HTO:0000411	sweetness suppresses bitterness	owl:Class	HTO:0000420	HTO:0000111	HTO:0000114	HTO:0000420	HTO:0000111	HTO:0000114	A taste interaction in which the presence of sweetness lowers the perceived intensity of bitterness.	HTO:0000000
HTO:0000412	sweetness suppresses alkaloid bitterness	owl:Class	HTO:0000420	HTO:0000111	HTO:0000134	HTO:0000420	HTO:0000111	HTO:0000134	A taste interaction in which the presence of sweetness lowers the perceived intensity of alkaloid bitterness.	HTO:0000000
HTO:0000413	sweetness suppresses thiourea bitterness	owl:Class	HTO:0000420	HTO:0000111	HTO:0000131	HTO:0000420	HTO:0000111	HTO:0000131	A taste interaction in which the presence of sweetness lowers the perceived intensity of thiourea bitterness.	HTO:0000000
HTO:0000414	saltiness suppresses bitterness	owl:Class	HTO:0000420	HTO:0000113	HTO:0000114	HTO:0000420	HTO:0000113	HTO:0000114	A taste interaction in which the presence of saltiness lowers the perceived intensity of bitterness.	HTO:0000000
HTO:0000415	sweetness suppresses sourness	owl:Class	HTO:0000420	HTO:0000111	HTO:0000112	HTO:0000420	HTO:0000111	HTO:0000112	A taste interaction in which the presence of sweetness lowers the perceived intensity of sourness.	HTO:0000000
HTO:0000416	sourness suppresses sweetness	owl:Class	HTO:0000420	HTO:0000112	HTO:0000111	HTO:0000420	HTO:0000112	HTO:0000111	A taste interaction in which the presence of sourness lowers the perceived intensity of sweetness.	HTO:0000000
HTO:0000417	bitterness suppresses sweetness	owl:Class	HTO:0000420	HTO:0000114	HTO:0000111	HTO:0000420	HTO:0000114	HTO:0000111	A taste interaction in which the presence of bitterness lowers the perceived intensity of sweetness.	HTO:0000000
HTO:0000418	thiourea bitterness suppresses sweetness	owl:Class	HTO:0000420	HTO:0000131	HTO:0000111	HTO:0000420	HTO:0000131	HTO:0000111	A taste interaction in which the presence of thiourea bitterness lowers the perceived intensity of sweetness.	HTO:0000000
HTO:0000419	sourness enhances saltiness	owl:Class	HTO:0000421	HTO:0000112	HTO:0000113	HTO:0000421	HTO:0000112	HTO:0000113	A taste interaction in which the presence of sourness raises the perceived intensity of saltiness.	HTO:0000000
```

Definition source is `HTO:0000000` because the *rule* is HTO's abstraction; the evidence is on the observations.

- [ ] **Step 4: Create `src/interactions/observations.tsv`** — move each v1 row's `demonstrated_with`, `condition`, `citation` here verbatim (copy the condition text exactly from the v1 `interactions.tsv`, `git show 5e94281:src/templates/interactions.tsv`):

```
observation_id	rule	demonstrated_with	condition	source_type	citation
obs-411-mennella2015	HTO:0000411	CHEBI:17992|CHEBI:15854	<v1 condition text for HTO:0000411>	literature	PMID:25381313
obs-412-mennella2015	HTO:0000412	CHEBI:17992|CHEBI:27732	<v1 condition text for HTO:0000412>	literature	PMID:25381313
obs-413-mennella2015	HTO:0000413	CHEBI:17992|CHEBI:8502	<v1 condition text for HTO:0000413>	literature	PMID:25381313
obs-414-kroeze1995	HTO:0000414	CHEBI:26710|CHEBI:15854	<v1 condition text for HTO:0000414>	literature	PMID:7878097
obs-415-frank1991	HTO:0000415	CHEBI:17992|CHEBI:30769	<v1 condition text for HTO:0000415>	literature	PMID:2011446
obs-416-junge2020	HTO:0000416	CHEBI:30769|CHEBI:17992	<v1 condition text for HTO:0000416>	literature	PMID:33050242
obs-417-prescott2001	HTO:0000417	CHEBI:15854|CHEBI:17992	<v1 condition text for HTO:0000417>	literature	PMID:11595676
obs-418-lawless1979	HTO:0000418	CHEBI:46261|CHEBI:17992	<v1 condition text for HTO:0000418>	literature	PMID:479396
obs-419-2023	HTO:0000419	CHEBI:30769|CHEBI:26710	<v1 condition text for HTO:0000419>	literature	PMID:37648516
```

The `<v1 condition text …>` placeholders are filled by copying; the file must contain no angle brackets when committed (`grep -c '<v1' src/interactions/observations.tsv` → 0). The first-author slugs in `observation_id` are from the esummary titles/authors printed by `verify_citations.py`; if an author differs, fix the slug — it is an identifier, not a claim.

- [ ] **Step 5: Obsolete the effect vocabulary and property** — in `src/templates/profiles.tsv` add a column `AT owl:deprecated^^xsd:boolean` (template string identical) and change the three rows:

```
HTO:0000230	obsolete taste interaction effect	owl:Class	…	true	OBSOLETE. Replaced by the classes HTO:0000420 suppression interaction and HTO:0000421 enhancement interaction.	HTO:0000000
HTO:0000231	obsolete suppression	HTO:0000230	…	true	OBSOLETE. Use HTO:0000420.	HTO:0000000
HTO:0000232	obsolete enhancement	HTO:0000230	…	true	OBSOLETE. Use HTO:0000421.	HTO:0000000
```

and add:

```
HTO:0000420	suppression interaction	owl:Class	HTO:0000410	…		A taste interaction in which the presence of the agent quality lowers the perceived intensity of the target quality.	HTO:0000000
HTO:0000421	enhancement interaction	owl:Class	HTO:0000410	…		A taste interaction in which the presence of the agent quality raises the perceived intensity of the target quality.	HTO:0000000
```

Update `HTO:0000410`'s definition to: `A class of observations in which the presence of one perceptual taste quality alters the perceived intensity of another, established by cited studies using named chemical stimuli; each rule is a subclass naming its agent and target.`

In `src/templates/properties.tsv` add a `AT owl:deprecated^^xsd:boolean` column and set `HTO:0000089` to label `obsolete interaction effect`, deprecated `true`, definition prefixed `OBSOLETE. The effect is now the rule's parent class (HTO:0000420 or HTO:0000421).`

- [ ] **Step 6: Write `scripts/interactions2rdf.py`**

```python
#!/usr/bin/env python3
"""Convert src/interactions/observations.tsv into instance data: one observation
per cited study, typed by the rule class it instantiates. Rules are classes in
hto.owl; observations are data, so the release carries no punned compounds."""
from __future__ import annotations
import argparse, csv, pathlib, re, sys
from rdflib import Graph, Literal, RDF, RDFS
from hto_common import (EX, EVIDENCE, ROOT, add_provenance, bind_all, curie_to_iri, hto,
                        load_curator, template_rows, PMID_RE, DOI_RE)

CHEBI_RE = re.compile(r"^CHEBI:\d+$")


class ObservationError(Exception):
    pass


def known_rules() -> set[str]:
    return {r["ID"].strip() for r in template_rows("interactions.tsv")}


def imported_curies() -> set[str]:
    g = Graph(); g.parse(ROOT / "src" / "imports" / "hto_imports.ttl", format="turtle")
    out = set()
    for s in g.subjects(RDFS.label, None):
        s = str(s)
        if s.startswith("http://purl.obolibrary.org/obo/"):
            out.add(s.rsplit("/", 1)[1].replace("_", ":", 1))
    return out


def convert(tsv: pathlib.Path, out: pathlib.Path) -> int:
    rules, imported, curator = known_rules(), imported_curies(), load_curator()
    g = Graph(); bind_all(g)
    errors, n = [], 0
    with open(tsv) as fh:
        for i, row in enumerate(csv.DictReader(fh, delimiter="\t"), start=2):
            oid = (row.get("observation_id") or "").strip()
            rule = (row.get("rule") or "").strip()
            compounds = [c.strip() for c in (row.get("demonstrated_with") or "").split("|") if c.strip()]
            cond = (row.get("condition") or "").strip()
            ev = (row.get("source_type") or "").strip().lower()
            cit = (row.get("citation") or "").strip()
            bad = False
            if not oid:
                errors.append(f"line {i}: observation_id is empty"); bad = True
            if rule not in rules:
                errors.append(f"line {i}: rule {rule} is not a rule in src/templates/interactions.tsv"); bad = True
            if len(compounds) < 2:
                errors.append(f"line {i}: demonstrated_with needs at least two compounds"); bad = True
            for c in compounds:
                if not CHEBI_RE.match(c) or c not in imported:
                    errors.append(f"line {i}: compound {c} is not an imported CHEBI term"); bad = True
            if not cond:
                errors.append(f"line {i}: condition is empty"); bad = True
            if ev not in EVIDENCE:
                errors.append(f"line {i}: source_type {ev!r} is not one of {', '.join(EVIDENCE)}"); bad = True
            if not (PMID_RE.match(cit) or DOI_RE.match(cit)):
                errors.append(f"line {i}: citation {cit!r} is not a PMID: or doi:"); bad = True
            if bad:
                continue
            node = EX[f"interaction/{oid}"]
            g.add((node, RDF.type, curie_to_iri(rule)))
            for c in compounds:
                g.add((node, hto("0000090"), curie_to_iri(c)))
            g.add((node, hto("0000095"), Literal(cond)))
            add_provenance(g, node, cit, EVIDENCE[ev], curator)
            n += 1
    if errors:
        raise ObservationError("\n".join(errors))
    out.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=out, format="turtle")
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tsv", type=pathlib.Path, nargs="?", default=ROOT / "src/interactions/observations.tsv")
    ap.add_argument("out", type=pathlib.Path, nargs="?", default=ROOT / "data/rdf/interactions.ttl")
    a = ap.parse_args()
    try:
        n = convert(a.tsv, a.out)
    except ObservationError as exc:
        print(f"error: {exc}", file=sys.stderr); return 1
    print(f"wrote {a.out}: {n} interaction observations"); return 0


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    raise SystemExit(main())
```

Put the `sys.path.insert` line **before** the `from hto_common import` (module-level, right after the stdlib imports), otherwise the import fails when run as a script.

- [ ] **Step 7: Update consumers**
  - `scripts/profile2rdf.py`: replace its local `sheet_rows`, `_CommentStrippingReader`, `template_rows`, `EVIDENCE`, `PMID_RE`, `DOI_RE`, `hto`, `curie_to_iri`, `OBO`, `EX` with imports from `hto_common` (add `sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))` first). `load_interactions()` keeps reading the `target` column — unchanged behaviour.
  - `scripts/interactions_md.py`: read rules from the template and observations from `src/interactions/observations.tsv`; the table gets one row per observation with a `Rule` column, and a second short table "Rules" (rule, agent, effect, target, observations count). Effect text: `"suppresses" if row["effect"] == "HTO:0000420" else "enhances"`.
  - `queries/cq12.rq` → 

```sparql
PREFIX hto:  <http://purl.obolibrary.org/obo/HTO_>
PREFIX obo:  <http://purl.obolibrary.org/obo/>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX prov: <http://www.w3.org/ns/prov#>
# What suppresses bitterness, on what evidence, demonstrated with what compounds?
# Rules are classes (TBox); observations are instance data (ABox). Both together.
SELECT ?ruleLabel ?agentLabel ?targetLabel ?obs ?compoundLabel ?condition ?source
WHERE {
  ?rule rdfs:subClassOf hto:0000420 ;
        rdfs:subClassOf ?ra , ?rt ; rdfs:label ?ruleLabel .
  ?ra owl:onProperty hto:0000087 ; owl:someValuesFrom ?agent .
  ?rt owl:onProperty hto:0000088 ; owl:someValuesFrom ?target .
  ?target rdfs:subClassOf* hto:0000114 ; rdfs:label ?targetLabel .
  ?agent rdfs:label ?agentLabel .
  ?obs rdf:type ?rule .
  OPTIONAL { ?obs hto:0000090 ?compound . ?compound rdfs:label ?compoundLabel }
  OPTIONAL { ?obs hto:0000095 ?condition }
  OPTIONAL { ?obs prov:wasDerivedFrom ?source }
} ORDER BY ?ruleLabel ?obs
```

  - `scripts/validate.py`: add `--interactions` (default `data/rdf/interactions.ttl`) parsed like the others.
  - `Makefile` `validate` target: add `$(PYTHON) scripts/interactions2rdf.py` before `validate.py`; `interactions-doc` unchanged.
  - `tests/test_profiles_ontology.py`: remove `"0000230"` from `VOCABULARY`; in `NEW_PROPERTIES` change `0000089` label to `"obsolete interaction effect"`; replace `test_interaction_individuals_reach_the_release` with:

```python
def test_interaction_rules_reach_the_release_as_classes():
    g = graph()
    built = {s for s in g.subjects(RDF.type, OWL.Class)
             if str(s).startswith(HTO + "00004") and 411 <= int(str(s)[-7:]) <= 419}
    assert len(built) == len(interaction_rows())
```

and in `test_every_interaction_row_is_complete` drop the `demonstrated_with`/`condition`/`citation` checks (they moved to observations) and check `row["effect"] in ("HTO:0000420", "HTO:0000421")`.

- [ ] **Step 8: Build, run, regenerate docs**

Run: `make build && make validate && python scripts/interactions_md.py && python -m pytest tests/ -q`
Expected: `cq12.rq` PASS with ≥ 8 rows; all tests pass.

- [ ] **Step 9: Commit**

```bash
git add -A src/templates src/interactions scripts queries Makefile tests docs/interactions.md data/rdf/interactions.ttl hto.owl hto.obo hto.json
git commit -m "feat: interaction rules as classes, cited observations as instance data (D-P3, D-P4)"
```

---

### Task 4: Generalised genotype model and un-punned taster groups

**Files:**
- Modify: `src/templates/core.tsv`, `src/templates/properties.tsv`, `src/templates/profiles.tsv`
- Modify: `scripts/published2rdf.py` (use the new diplotype individuals), `tests/test_published.py`, `tests/test_profiles_ontology.py`
- Test: `tests/test_genotype.py`

**Interfaces:**
- Produces: `HTO:0000027 taste receptor diplotype` (class, parent of `HTO:0000015`), `HTO:0000028 TAS2R38 haplotype` (class ⊑ IAO:0000030), haplotype individuals `HTO:0000031`–`0000036` (PAV, AVI, AAV, PVI, AAI, PAI), diplotype individuals `HTO:0000037 TAS2R38 PAV/PAV`, `0000038 PAV/AVI`, `0000039 AVI/AVI` (type `HTO:0000015`), property `HTO:0000600 has haplotype` (obj, domain 0000015, range 0000028), annotation property `HTO:0000605 defined by variant` (string, e.g. `rs713598=G;rs1726866=C;rs10246939=T`), `HTO:0000096` re-typed as **annotation** property, groups 224–226 point at 0000037–39.

- [ ] **Step 1: Write the failing tests** — `tests/test_genotype.py`:

```python
import pathlib, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"
def T(l): return rdflib.URIRef(HTO + l)
def graph():
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml"); return g

def test_diplotype_hierarchy_and_individuals():
    g = graph()
    assert (T("0000015"), RDFS.subClassOf, T("0000027")) in g
    for l, lab in {"0000031": "PAV", "0000032": "AVI", "0000033": "AAV",
                   "0000034": "PVI", "0000035": "AAI", "0000036": "PAI"}.items():
        assert (T(l), RDF.type, T("0000028")) in g and (T(l), RDFS.label, rdflib.Literal(lab)) in g
    assert (T("0000037"), RDF.type, T("0000015")) in g
    assert set(g.objects(T("0000038"), T("0000600"))) == {T("0000031"), T("0000032")}

def test_groups_point_at_individuals_and_classes_without_punning():
    g = graph()
    assert (T("0000224"), T("0000097"), T("0000037")) in g
    assert (T("0000226"), T("0000097"), T("0000039")) in g
    assert (T("0000096"), RDF.type, OWL.AnnotationProperty) in g
    assert (T("0000229"), T("0000096"), T("0000014")) in g
    for l in ("0000012", "0000013", "0000014", "0000015"):
        assert (T(l), RDF.type, OWL.NamedIndividual) not in g, f"{l} is still punned"
```

- [ ] **Step 2: Run to see them fail** — `python -m pytest tests/test_genotype.py -q`.

- [ ] **Step 3: Edit `src/templates/core.tsv`** — add columns `I HTO:0000600 SPLIT=|` and `A HTO:0000605` (template strings identical to headers), change `HTO:0000015`'s parent to `HTO:0000027`, and append:

```
HTO:0000027	taste receptor diplotype	owl:Class	IAO:0000030			An information content entity recording the pair of haplotypes a person carries at a locus relevant to taste perception.	HTO:0000000
HTO:0000028	TAS2R38 haplotype	owl:Class	IAO:0000030			An information content entity recording the combination of amino acid states at TAS2R38 positions 49 (rs713598), 262 (rs1726866) and 296 (rs10246939) on one chromosome.	PMID:12595690
HTO:0000031	PAV	HTO:0000028		rs713598=C;rs1726866=T;rs10246939=G	The TAS2R38 haplotype proline-49, alanine-262, valine-296: the common taster haplotype.	PMID:12595690
HTO:0000032	AVI	HTO:0000028		rs713598=G;rs1726866=C;rs10246939=A	The TAS2R38 haplotype alanine-49, valine-262, isoleucine-296: the common non-taster haplotype.	PMID:12595690
HTO:0000033	AAV	HTO:0000028		rs713598=G;rs1726866=T;rs10246939=G	A rare TAS2R38 haplotype, alanine-49, alanine-262, valine-296.	PMID:12595690
HTO:0000034	PVI	HTO:0000028		rs713598=C;rs1726866=C;rs10246939=A	A rare TAS2R38 haplotype, proline-49, valine-262, isoleucine-296.	PMID:12595690
HTO:0000035	AAI	HTO:0000028		rs713598=G;rs1726866=T;rs10246939=A	A rare TAS2R38 haplotype, alanine-49, alanine-262, isoleucine-296.	PMID:12595690
HTO:0000036	PAI	HTO:0000028		rs713598=C;rs1726866=T;rs10246939=A	A rare TAS2R38 haplotype, proline-49, alanine-262, isoleucine-296.	PMID:12595690
HTO:0000037	TAS2R38 PAV/PAV	HTO:0000015	HTO:0000031|HTO:0000031		The diplotype of a person carrying PAV on both chromosomes.	PMID:12595690
HTO:0000038	TAS2R38 PAV/AVI	HTO:0000015	HTO:0000031|HTO:0000032		The diplotype of a person carrying one PAV and one AVI haplotype.	PMID:12595690
HTO:0000039	TAS2R38 AVI/AVI	HTO:0000015	HTO:0000032|HTO:0000032		The diplotype of a person carrying AVI on both chromosomes.	PMID:12595690
```

The rs allele letters above are the executor's responsibility to confirm against dbSNP/Ensembl before commit (`https://rest.ensembl.org/variation/human/rs713598?content-type=application/json`); if any letter cannot be confirmed, leave the `defined by variant` cell as the rs IDs only (`rs713598;rs1726866;rs10246939`) and say so in the term's comment. The core template's `ID` column must still be followed by `LABEL	TYPE	SC %` for the class rows; individual rows put their class in `TYPE` and leave `SC %` blank (same convention as `profiles.tsv`).

- [ ] **Step 4: Edit `src/templates/properties.tsv`** — add rows:

```
HTO:0000600	has haplotype	owl:ObjectProperty	HTO:0000015	HTO:0000028	Relates a diplotype to one of the two haplotypes that compose it; asserted twice for a homozygote.	HTO:0000000
HTO:0000605	defined by variant	owl:AnnotationProperty			The dbSNP variants and alleles that define a haplotype, as a semicolon-separated string of rsID=allele pairs.	HTO:0000000
```

and change `HTO:0000096` to `owl:AnnotationProperty` with empty domain/range and definition `Names the taster status class that defines a phenotype-defined taster group's membership. An annotation property so that the status stays a class.`

- [ ] **Step 5: Edit `src/templates/profiles.tsv`** — change the header `I HTO:0000096` to `AI HTO:0000096` (annotation with IRI value) and the groups 224–226 to point at `HTO:0000037`, `HTO:0000038`, `HTO:0000039`.

- [ ] **Step 6: `scripts/published2rdf.py`** — map `row["diplotype"]` through `{"PAV/PAV": "0000037", "PAV/AVI": "0000038", "AVI/AVI": "0000039"}` and use `hto(local)` for the `HTO:0000065` object instead of minting `EX["diplotype/…"]`; unknown diplotypes still mint a local node typed `HTO:0000015`. In `tests/test_published.py::test_published_graph_has_diplotype_groups_and_citation` replace the `diplotypes` assertion with `assert len(set(g.objects(None, rdflib.URIRef(HTO + "0000065")))) >= 3`.

- [ ] **Step 7: Build and test**

Run: `make build && make report && python -m pytest tests/ -q`
Expected: all pass; `tests/test_profiles_ontology.py::test_taster_groups_point_back_at_the_v1_core` still passes because 227–229 still name 0000012–14 (now via the annotation property; update that test's property lookup to `term("0000096")` unchanged — rdflib reads annotation assertions as plain triples).

- [ ] **Step 8: Commit**

```bash
git add src/templates/core.tsv src/templates/properties.tsv src/templates/profiles.tsv scripts/published2rdf.py tests/test_genotype.py tests/test_published.py tests/test_profiles_ontology.py hto.owl hto.obo hto.json
git commit -m "feat: haplotype/diplotype model for TAS2R38; taster groups no longer pun classes"
```

---

### Task 5: Reified tastant and composition claims with ECO/PROV evidence

**Files:**
- Modify: `src/templates/profiles.tsv` (claim classes), `src/templates/properties.tsv` (claim properties; widen domains), `src/external_terms.tsv` (ECO×3, UO×2), `src/imports/hto_imports.ttl` (rebuild)
- Create: `mappings/hto-eco.sssom.tsv`
- Modify: `scripts/mappings2rdf.py` (ECO prefix), `scripts/profile2rdf.py` (emit composition claims + PROV), `scripts/published2rdf.py` (PROV)
- Test: `tests/test_claims.py`; update `tests/test_profiles_ontology.py` NEW_PROPERTIES domains for `0000093`/`0000094` → `HTO:0000440`

**Interfaces:**
- Produces: `HTO:0000440 taste claim` ⊑ IAO:0000030 (new common parent); `HTO:0000400` ⊑ 0000440; `HTO:0000430 tastant taste claim` ⊑ 0000440; `HTO:0000431 food composition claim` ⊑ 0000440. Properties: `HTO:0000601 claim compound` (obj, range CHEBI:24431), `HTO:0000602 claim quality` (obj, domain 0000430, range 0000100), `HTO:0000603 claim food` (obj, domain 0000431), `HTO:0000604 claim taster group` (obj, domain 0000430, range 0000220), `HTO:0000606 concentration value` (data, domain 0000430, xsd:decimal), `HTO:0000607 concentration unit` (obj, domain 0000430). `HTO:0000082 entry level`, `0000093`, `0000094` domains widen to `HTO:0000440`. KG1 (plan 2) emits `HTO:0000430` instances with exactly these properties.
- `profile2rdf.py` emits, per `food_tastants.csv` row: `ex:composition/<food_key>/<chebi_local>` typed `HTO:0000431`, with `0000603` food, `0000601` compound, provenance; **and keeps** the shortcut `food HTO:0000086 compound`.

- [ ] **Step 1: Write the failing tests** — `tests/test_claims.py`:

```python
import pathlib, subprocess, sys, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"; OBO = "http://purl.obolibrary.org/obo/"
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
def T(l): return rdflib.URIRef(HTO + l)
def graph():
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml"); return g

def test_claim_classes_share_a_parent():
    g = graph()
    for l in ("0000400", "0000430", "0000431"):
        assert (T(l), RDFS.subClassOf, T("0000440")) in g
    assert (T("0000440"), RDFS.subClassOf, rdflib.URIRef(OBO + "IAO_0000030")) in g
    assert set(g.objects(T("0000093"), RDFS.domain)) == {T("0000440")}

def test_eco_terms_imported_and_mapped():
    g = graph()
    for l in ("ECO_0000033", "ECO_0000006", "ECO_0000205"):
        assert (rdflib.URIRef(OBO + l), RDFS.label, None) in g
    m = rdflib.Graph(); m.parse(ROOT / "mappings" / "mappings.ttl", format="turtle")
    skos = rdflib.Namespace("http://www.w3.org/2004/02/skos/core#")
    assert (T("0000241"), skos.closeMatch, rdflib.URIRef(OBO + "ECO_0000033")) in m

def test_composition_claim_carries_prov_and_evidence(tmp_path):
    """Review focus 3."""
    prof = tmp_path / "p.csv"; prof.write_text(
        "food_id,food_label,quality,level,phase,taster_group,source_type,source,explained_by\n"
        "FOODON:03306174,grapefruit juice,bitterness,strong,,,literature,PMID:9250119,\n")
    tast = tmp_path / "t.csv"; tast.write_text(
        "food_id,food_label,tastant,source_type,source\n"
        "FOODON:03306174,grapefruit juice,CHEBI:28819,literature,PMID:9250119\n")
    out = tmp_path / "p.ttl"
    r = subprocess.run([sys.executable, "scripts/profile2rdf.py", str(prof), str(out),
                        "--tastants", str(tast), "--gap-report", str(tmp_path / "g.md")],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    g = rdflib.Graph(); g.parse(out, format="turtle")
    claims = list(g.subjects(RDF.type, T("0000431")))
    assert len(claims) == 1
    c = claims[0]
    assert (c, T("0000601"), rdflib.URIRef(OBO + "CHEBI_28819")) in g
    assert (c, T("0000603"), rdflib.URIRef(OBO + "FOODON_03306174")) in g
    assert (c, T("0000094"), T("0000241")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:9250119")) in g
    assert (rdflib.URIRef(OBO + "FOODON_03306174"), T("0000086"), rdflib.URIRef(OBO + "CHEBI_28819")) in g
    entry = next(g.subjects(RDF.type, T("0000400")))
    assert (entry, PROV.wasDerivedFrom, None) in g
```

- [ ] **Step 2: Run to see them fail.**

- [ ] **Step 3: Templates and imports**
  - `src/external_terms.tsv` append: `ECO:0000033	eco	author statement supported by traceable reference, for 'literature'`, `ECO:0000006	eco	experimental evidence, for 'panel data'`, `ECO:0000205	eco	curator inference, for 'expert assertion'`, `UO:0000063	uo	millimolar`, `UO:0000064	uo	micromolar`, `UO:0000000	uo	unit, range of 'concentration unit'`. Run `python scripts/build_imports.py` (network).
  - `src/templates/profiles.tsv` add:

```
HTO:0000440	taste claim	owl:Class	IAO:0000030	…	An information content entity asserting something about taste — a food's profile, a compound's taste, or a food's composition — that carries its own evidence type and source.	HTO:0000000
HTO:0000430	tastant taste claim	owl:Class	HTO:0000440	…	A taste claim that a chemical entity elicits a perceptual taste quality, optionally at a stated concentration and for a stated taster group.	HTO:0000000
HTO:0000431	food composition claim	owl:Class	HTO:0000440	…	A taste claim that a kind of food or drink contains a chemical entity capable of eliciting a taste quality.	HTO:0000000
```

and change `HTO:0000400`'s `SC %` to `HTO:0000440`.
  - `src/templates/properties.tsv` add:

```
HTO:0000601	claim compound	owl:ObjectProperty		CHEBI:24431	Relates a tastant taste claim or a food composition claim to the chemical entity it is about.	HTO:0000000
HTO:0000602	claim quality	owl:ObjectProperty	HTO:0000430	HTO:0000100	Relates a tastant taste claim to the perceptual taste quality it asserts the compound elicits.	HTO:0000000
HTO:0000603	claim food	owl:ObjectProperty	HTO:0000431		Relates a food composition claim to the kind of food or drink it is about.	HTO:0000000
HTO:0000604	claim taster group	owl:ObjectProperty	HTO:0000430	HTO:0000220	Relates a tastant taste claim to the group of tasters for whom it is asserted to hold.	HTO:0000000
HTO:0000606	concentration value	owl:DataProperty	HTO:0000430		The numeric concentration at which a tastant taste claim was observed.	HTO:0000000
HTO:0000607	concentration unit	owl:ObjectProperty	HTO:0000430	UO:0000000	Relates a tastant taste claim's concentration value to its unit.	HTO:0000000
```

and set the DOMAIN of `HTO:0000082`, `HTO:0000093`, `HTO:0000094` to `HTO:0000440`.
  - `mappings/hto-eco.sssom.tsv` (same header block as the other files, `mapping_set_id: https://w3id.org/hto/mappings/hto-eco`):

```
subject_id	subject_label	predicate_id	object_id	object_label	mapping_justification	comment
HTO:0000241	literature	skos:closeMatch	ECO:0000033	author statement supported by traceable reference	semapv:ManualMappingCuration	A claim taken from a publication identified by PMID or DOI.
HTO:0000242	panel data	skos:closeMatch	ECO:0000006	experimental evidence	semapv:ManualMappingCuration	Ratings collected from a sensory panel.
HTO:0000243	expert assertion	skos:closeMatch	ECO:0000205	curator inference	semapv:ManualMappingCuration	A domain expert's judgement unaccompanied by data.
HTO:0000244	personal tasting	skos:broadMatch	ECO:0000006	experimental evidence	semapv:ManualMappingCuration	One person's own tasting; experimental in form, n=1 in weight.
```

  - `scripts/mappings2rdf.py` `PREFIXES` add `"ECO": OBO + "ECO_"`, `"UO": OBO + "UO_"`, `"SO": OBO + "SO_"`.

- [ ] **Step 4: Converters**
  - `scripts/profile2rdf.py`: replace the three `graph.add` lines for `0000093`/`0000094` on `entry` with `add_provenance(graph, entry, source, evidence_local, curator)` where `curator = load_curator()` at the top of `convert`. In the tastants loop, after the shortcut triple add:

```python
                chebi_local = tastant.split(":", 1)[1]
                claim = EX[f"composition/{food_key}/{chebi_local}"]
                graph.add((claim, RDF.type, hto("0000431")))
                graph.add((claim, hto("0000603"), food))
                graph.add((claim, hto("0000601"), curie_to_iri(tastant)))
                add_provenance(graph, claim, source, EVIDENCE[evidence_text], curator)
```

(`food_key` comes from `resolved[1]`; unpack `food, food_key = resolved` instead of `food = resolved[0]`.)
  - `scripts/published2rdf.py`: import `add_provenance, load_curator, source_iri` from `hto_common`; replace the two `DCTERMS.source` literal lines with `add_provenance(g, group, row["citation"], "0000241", curator)` / same for `datum`.

- [ ] **Step 5: Build, validate, test**

Run: `make build && make validate && python -m pytest tests/ -q`
Expected: all pass; `cq13` still returns ≥ 3 rows (shortcut triple kept); `cq14` passes (uses 0000093/0000094 which `add_provenance` still writes).

- [ ] **Step 6: Commit**

```bash
git add -A src mappings scripts tests hto.owl hto.obo hto.json data/rdf
git commit -m "feat: reified tastant and composition claims; ECO mappings and PROV-O provenance on every claim"
```

---

### Task 6: Per-annotation sources and bounded lexicon completion

**Files:**
- Modify: `src/templates/qualities.tsv` (add `>A IAO:0000119` after `A rdfs:comment`; new rows), `src/external_terms.tsv` (CHEBI iron(2+) sulfate), `src/interactions/observations.tsv` (+1 observation), `src/templates/interactions.tsv` (+1 rule)
- Test: `tests/test_lexicon.py`

**Interfaces:**
- Produces: `HTO:0000126 alkaline taste` (candidate), `HTO:0000163 warming sensation`, `HTO:0000164 numbing sensation` (chemesthetic), `HTO:0000422 sweetness suppresses metallic taste` (rule) with observation from PMID:38147162.

- [ ] **Step 1: Write the failing tests** — `tests/test_lexicon.py`:

```python
import pathlib, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"
def T(l): return rdflib.URIRef(HTO + l)
def graph():
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml"); return g

def test_new_terms_sit_under_the_right_parents():
    g = graph()
    assert (T("0000126"), RDFS.subClassOf, T("0000120")) in g   # alkaline: candidate
    assert (T("0000163"), RDFS.subClassOf, T("0000140")) in g   # warming: chemesthetic
    assert (T("0000164"), RDFS.subClassOf, T("0000140")) in g   # numbing: chemesthetic
    assert (T("0000422"), RDFS.subClassOf, T("0000420")) in g   # metallic suppression rule

def test_editorial_comment_on_limonoid_bitterness_names_its_source_as_annotation():
    """findings 8.3: the comment's own source must be machine-readable."""
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml")
    hits = [a for a in g.subjects(OWL.annotatedSource, T("0000132"))
            if (a, OWL.annotatedProperty, RDFS.comment) in g
            and (a, rdflib.URIRef("http://purl.obolibrary.org/obo/IAO_0000119"), None) in g]
    assert hits, "rdfs:comment on HTO:0000132 carries no axiom-level IAO:0000119"
```

- [ ] **Step 2: Run to see them fail.**

- [ ] **Step 3: Edit `src/templates/qualities.tsv`** — append a column `>A IAO:0000119` (both header rows) and fill it with `HTO:0000000` for every row whose `A rdfs:comment` is non-empty. Append rows (keep the column order `ID LABEL TYPE SC% SC0061 SC0085 def defsource comment >A`):

```
HTO:0000126	alkaline taste	owl:Class	HTO:0000120			The candidate taste quality elicited by alkaline solutions such as sodium bicarbonate, described as soapy or lye-like; listed as a taste descriptor by ISO 5492 but without an established receptor.	ISO 5492:2008	Included because sensory panels record it; no receptor or transduction evidence is asserted.	HTO:0000000
HTO:0000163	warming sensation	owl:Class	HTO:0000140			The chemesthetic quality of warmth in the absence of a temperature change, elicited at low intensity by capsaicinoids, gingerols and ethanol.	HTO:0000000	Distinguished from pungency (HTO:0000142) by intensity and the absence of pain; panels record both.	HTO:0000000
HTO:0000164	numbing sensation	owl:Class	HTO:0000140			The chemesthetic quality of reduced sensation in part of the mouth, elicited by sanshool and by local anaesthetics such as eugenol.	HTO:0000000	Distinguished from tingling (HTO:0000144), which is a vibratory paraesthesia rather than a loss of sensation.	HTO:0000000
```

- [ ] **Step 4: Metallic-suppression rule** (findings §4.1 named it the strongest candidate) — look up the ChEBI term for iron(2+) sulfate: `curl -s "https://www.ebi.ac.uk/ols4/api/search?q=iron(2%2B)%20sulfate&ontology=chebi&exact=true"` and take the `obo_id` whose label is exactly `iron(2+) sulfate (anhydrous)` or `iron(2+) sulfate`; add it to `src/external_terms.tsv` (`chebi	ferrous sulfate, metallic taste stimulus`), rebuild imports. Add to `interactions.tsv`:

```
HTO:0000422	sweetness suppresses metallic taste	owl:Class	HTO:0000420	HTO:0000111	HTO:0000123	HTO:0000420	HTO:0000111	HTO:0000123	A taste interaction in which the presence of sweetness lowers the perceived intensity of metallic taste.	HTO:0000000
```

and to `observations.tsv` one row `obs-422-2023	HTO:0000422	CHEBI:17992|<the CHEBI id>	<condition text written from the abstract of PMID:38147162 after reading it via eutils efetch; must name 0.3 mM FeSO4 and that sucrose, citric acid and NaCl all lowered metallic ratings, sucrose most>	literature	PMID:38147162`. Run `python scripts/verify_citations.py --record` and confirm `PMID:38147162` prints `OK` with a title about metallic taste / ferrous sulfate; if it does not, do not ship the row.

- [ ] **Step 5: Build and test** — `make build && make report && make validate && python scripts/interactions_md.py && python -m pytest tests/ -q` → all pass, 0 violations.

- [ ] **Step 6: Commit**

```bash
git add -A src docs/interactions.md docs/verified-citations.tsv tests/test_lexicon.py hto.owl hto.obo hto.json data/rdf
git commit -m "feat: per-annotation sources, three lexicon terms, metallic-suppression rule from a read abstract"
```

---

### Task 7: Competency questions for the chain

**Files:**
- Create: `queries/cq15.rq`, `queries/cq16.rq`
- Modify: `tests/test_queries.py` (PASS count ≥ 16), `docs/findings.md` §6 table (Task 9 writes the prose; this task adds the rows)

- [ ] **Step 1: Write the failing test** — in `tests/test_queries.py` change `>= 14` to `>= 16` and add:

```python
def test_chain_questions_return_rows(tmp_path):
    r = subprocess.run([sys.executable, "scripts/validate.py"], cwd=ROOT, capture_output=True, text=True)
    for cq in ("cq15", "cq16"):
        assert f"PASS  {cq}" in r.stdout, r.stdout
```

- [ ] **Step 2: `queries/cq15.rq`** — TBox: which receptor genes detect which qualities, with the citation on the axiom:

```sparql
PREFIX hto:  <http://purl.obolibrary.org/obo/HTO_>
PREFIX obo:  <http://purl.obolibrary.org/obo/>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
# For each quality with a receptor axiom: the receptor gene (or gene family)
# and the citation annotated on that axiom. TBox only.
SELECT ?qualityLabel ?receptorLabel ?citation WHERE {
  ?quality rdfs:subClassOf ?r ; rdfs:label ?qualityLabel .
  ?r owl:onProperty hto:0000062 ; owl:someValuesFrom ?receptor .
  OPTIONAL { ?receptor rdfs:label ?receptorLabel }
  OPTIONAL {
    ?ax owl:annotatedSource ?quality ; owl:annotatedProperty rdfs:subClassOf ;
        owl:annotatedTarget ?r ; obo:IAO_0000119 ?citation .
  }
} ORDER BY ?qualityLabel ?receptorLabel
```

- [ ] **Step 3: `queries/cq16.rq`** — ABox: the genotype chain over the seed data: which foods carry a profile entry for a quality detected by TAS2R38, and which taster groups differ on it:

```sparql
PREFIX hto:  <http://purl.obolibrary.org/obo/HTO_>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
# Foods whose profile names a quality detected by TAS2R38, with every taster
# group that carries a level for it. This is the spec's chain question in
# seed-data form; KG1 and KG2 extend it to compounds and published cohorts.
SELECT ?foodLabel ?qualityLabel ?groupLabel ?levelLabel WHERE {
  ?quality rdfs:subClassOf ?r .
  ?r owl:onProperty hto:0000062 ; owl:someValuesFrom <https://identifiers.org/hgnc/9584> .
  ?food hto:0000080 ?entry ; rdfs:label ?foodLabel .
  ?entry hto:0000081 ?q2 ; hto:0000084 ?group ; hto:0000082 ?level .
  ?q2 rdfs:subClassOf* ?quality ; rdfs:label ?qualityLabel .
  ?group rdfs:label ?groupLabel . ?level rdfs:label ?levelLabel .
} ORDER BY ?foodLabel ?groupLabel
```

The seed `example_profiles.csv` has PROP-strip rows with quality `bitterness` — change those three rows' `quality` to `thiourea bitterness` (it is what the strip elicits, and the v1 sheet under-specified it) so cq16 returns 3 rows; keep `cq10`/`cq11` passing (they match `rdfs:subClassOf* hto:0000114`).

- [ ] **Step 4: Run** — `make validate && python -m pytest tests/test_queries.py -q` → `cq15` ≥ 14 rows, `cq16` 3 rows, tests pass.

- [ ] **Step 5: Commit**

```bash
git add queries/cq15.rq queries/cq16.rq tests/test_queries.py data/raw/example_profiles.csv data/rdf/profiles.ttl
git commit -m "feat: competency questions for the receptor chain (cq15 TBox, cq16 ABox)"
```

---

### Task 8: QC — punning, reachability, metrics

**Files:**
- Create: `queries/qc_punning.rq`, `scripts/metrics.py`, `docs/qa/metrics.md`
- Modify: `queries/qc_orphan.rq`, `Makefile` (`metrics` target; `test` runs it)
- Test: `tests/test_qc.py`

- [ ] **Step 1: Write the failing tests** — `tests/test_qc.py`:

```python
import pathlib, subprocess, sys, rdflib
from rdflib.namespace import OWL, RDF
ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"

def test_no_class_individual_punning():
    """Review focus 5. No IRI in the release is both a class and an individual."""
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml")
    classes = set(g.subjects(RDF.type, OWL.Class))
    individuals = set(g.subjects(RDF.type, OWL.NamedIndividual))
    both = {str(x) for x in classes & individuals if isinstance(x, rdflib.URIRef)}
    assert not both, f"punned: {sorted(both)}"

def test_qc_queries_are_empty_and_metrics_match_the_build(tmp_path):
    r = subprocess.run([sys.executable, "scripts/validate.py"], cwd=ROOT, capture_output=True, text=True)
    assert "PASS  qc_punning.rq" in r.stdout and "PASS  qc_orphan.rq" in r.stdout, r.stdout
    out = tmp_path / "m.md"
    subprocess.run([sys.executable, "scripts/metrics.py", str(out)], cwd=ROOT, check=True)
    assert out.read_text() == (ROOT / "docs" / "qa" / "metrics.md").read_text(), "run `make metrics`"
```

- [ ] **Step 2: `queries/qc_punning.rq`**

```sparql
PREFIX owl: <http://www.w3.org/2002/07/owl#>
# QC: no IRI is both a class and a named individual. Must return nothing.
SELECT ?term WHERE { ?term a owl:Class , owl:NamedIndividual . FILTER(isIRI(?term)) }
```

- [ ] **Step 3: Strengthen `queries/qc_orphan.rq`** to reachability from the known roots:

```sparql
PREFIX hto:  <http://purl.obolibrary.org/obo/HTO_>
PREFIX obo:  <http://purl.obolibrary.org/obo/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
# Every HTO class must reach one of the imported parents HTO builds on, or one
# of the three deliberate HTO roots. Reachability, not merely 'has a parent'.
SELECT ?term WHERE {
  ?term a owl:Class . FILTER(STRSTARTS(STR(?term), "http://purl.obolibrary.org/obo/HTO_"))
  FILTER NOT EXISTS { ?term owl:deprecated true }
  FILTER NOT EXISTS {
    ?term rdfs:subClassOf* ?root .
    FILTER(?root IN (obo:PATO_0001241, obo:IAO_0000030, obo:IAO_0000032, obo:OBI_0000070,
                     obo:OBA_VT0001986, obo:SO_0000704, hto:0000002, hto:0000003, hto:0000018))
  }
}
```

- [ ] **Step 4: `scripts/metrics.py`** — writes a Markdown table of counts from `hto.owl` (HTO classes, obsolete classes, object/data/annotation properties, named individuals, imported classes by prefix, subclass axioms, existential restrictions, axiom annotations, rule classes, receptor genes) plus `data/rdf/*.ttl` triple counts:

```python
#!/usr/bin/env python3
"""Count what the release contains, so the paper's metrics table is generated, not typed."""
from __future__ import annotations
import pathlib, sys, collections, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"

def main(out: pathlib.Path) -> int:
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml")
    is_hto = lambda s: isinstance(s, rdflib.URIRef) and str(s).startswith(HTO)
    classes = [s for s in g.subjects(RDF.type, OWL.Class) if is_hto(s)]
    obsolete = [s for s in classes if (s, OWL.deprecated, rdflib.Literal(True)) in g]
    rows = [("HTO classes (active)", len(classes) - len(obsolete)),
            ("HTO classes (obsolete)", len(obsolete)),
            ("object properties", sum(1 for s in g.subjects(RDF.type, OWL.ObjectProperty) if is_hto(s))),
            ("data properties", sum(1 for s in g.subjects(RDF.type, OWL.DatatypeProperty) if is_hto(s))),
            ("annotation properties", sum(1 for s in g.subjects(RDF.type, OWL.AnnotationProperty) if is_hto(s))),
            ("named individuals", sum(1 for s in g.subjects(RDF.type, OWL.NamedIndividual) if is_hto(s))),
            ("interaction rule classes", sum(1 for s in classes if (s, RDFS.subClassOf, rdflib.URIRef(HTO + "0000420")) in g
                                              or (s, RDFS.subClassOf, rdflib.URIRef(HTO + "0000421")) in g)),
            ("receptor genes imported", sum(1 for s in g.subjects(RDF.type, OWL.Class) if str(s).startswith("https://identifiers.org/hgnc/"))),
            ("existential restrictions", sum(1 for s in g.subjects(OWL.someValuesFrom, None))),
            ("axiom annotations", sum(1 for s in g.subjects(OWL.annotatedSource, None)))]
    by_prefix = collections.Counter()
    for s in g.subjects(RDF.type, OWL.Class):
        s = str(s)
        if s.startswith("http://purl.obolibrary.org/obo/") and not s.startswith(HTO):
            by_prefix[s.rsplit("/", 1)[1].split("_", 1)[0]] += 1
    lines = ["# Release metrics", "", "Generated by `scripts/metrics.py`; `make metrics` refreshes it.", "",
             "| Measure | Count |", "|---|---|"] + [f"| {k} | {v} |" for k, v in rows]
    lines += ["", "| Imported classes by source | Count |", "|---|---|"] + \
             [f"| {k} | {v} |" for k, v in sorted(by_prefix.items())]
    lines += ["", "| Instance graph | Triples |", "|---|---|"]
    for ttl in sorted((ROOT / "data" / "rdf").glob("*.ttl")):
        d = rdflib.Graph(); d.parse(ttl, format="turtle")
        lines.append(f"| `{ttl.relative_to(ROOT)}` | {len(d)} |")
    out.write_text("\n".join(lines) + "\n"); print(f"wrote {out}"); return 0

if __name__ == "__main__":
    raise SystemExit(main(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/qa/metrics.md"))
```

Makefile: `metrics: validate` → `$(PYTHON) scripts/metrics.py`; `test: report validate metrics`.

- [ ] **Step 5: Run** — `make test` → 0 violations, all CQs pass, `qc_punning` 0 rows, pytest green. If `qc_orphan` now lists classes, they are real orphans: parent them (e.g. `HTO:0000027` under IAO:0000030 is already set) rather than extend the allow-list.

- [ ] **Step 6: Commit**

```bash
git add queries/qc_punning.rq queries/qc_orphan.rq scripts/metrics.py docs/qa/metrics.md Makefile tests/test_qc.py
git commit -m "qc: punning and reachability checks; generated release metrics"
```

---

### Task 9: Documentation of v2

**Files:**
- Modify: `README.md` (layers section → five layers incl. receptors; interactions section; claims; evidence; "what changed in v2"), `docs/findings.md` (§8 additions: D-P1–D-P6, the `>A` outcome from Task 1 Step 9, obsoletions), `docs/interactions.md` (regenerated)
- Create: `docs/schema.md` (Mermaid diagram of the five layers and the chain; the SVG for the paper is plan 4)

- [ ] **Step 1: README** — replace "Four-layer structure" with "Five-layer structure" adding *Layer 0 — Receptors and genotype* (`src/templates/receptors.tsv`, `receptor_axioms.tsv`, `core.tsv` haplotypes), update counts from `docs/qa/metrics.md` (copy the numbers, do not retype from memory), replace the "Interactions" paragraph (rules are classes; observations in `src/interactions/observations.tsv` → `data/rdf/interactions.ttl`; the OBO caveat about individuals now applies only to the slot vocabularies), add "Claims and evidence" (0000440 family, ECO mapping, PROV), and a short "Changes since v1" list naming the obsoleted IDs. Remove the sentence claiming 17 punned entities and state that `qc_punning.rq` enforces zero.
- [ ] **Step 2: findings.md** — add §9 "v2 design decisions" with D-P1…D-P6 verbatim from this plan's Decisions section, and §4.2 "receptor citations" listing the 15 PMIDs with one line each on what the abstract supports.
- [ ] **Step 3: `docs/schema.md`** — a Mermaid `classDiagram` with: HGNC gene → (detected by receptor) ← quality ← (claim quality) tastant taste claim → (claim compound) ChEBI; food → (has profile entry) profile entry → (holds for group) taster group → (group defined by diplotype) diplotype → (has haplotype) haplotype; taste interaction rule (agent, target) and observation; evidence type → ECO.
- [ ] **Step 4: Regenerate and check** — `make interactions-doc && make test`; `grep -n "17 entities" README.md` → nothing.
- [ ] **Step 5: Commit**

```bash
git add README.md docs/findings.md docs/interactions.md docs/schema.md
git commit -m "docs: describe HTO v2 — receptor layer, rule classes, claims, evidence model"
```

---

## Self-review

- **Spec coverage:** §3.1 → Task 1; §3.2 → Task 3; §3.3 → Task 5; §3.4 → Task 5 (ECO/PROV) + Task 2 (writer); §3.5 → Task 6; §3.6 → Tasks 6 (per-annotation sources), 8 (reachability, punning); §3.7 → deferred to plan 4 by decision D-P2 (recorded). Generalised genotype (§3.1 last bullet) → Task 4. New CQs (§6.1) → Task 7.
- **Placeholders:** the only bracketed items are the nine `<v1 condition text>` cells in Task 3 Step 4 and the two in Task 6 Step 4, each with the exact copy/read instruction and a grep that must return 0 before commit.
- **Type consistency:** `add_provenance(g, node, source, evidence_local, curator)` used identically in Tasks 3 and 5; `curie_to_iri` handles `HGNC:` in Task 2 and is relied on in Task 3; property IDs 0000600–0000607 consistent across Tasks 4, 5 and the file map; rule parent IDs 0000420/0000421 consistent across Tasks 3, 6, 7, 8.
- **Review Focus:** all five pinned to tests in Tasks 1, 3, 5, 3, 8.
