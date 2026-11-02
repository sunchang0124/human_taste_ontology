# HTO v2 Tastant KG Implementation Plan (plan 2 of 4)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build KG1, the Tastant KG: ~4,000 ChemTastesDB compounds as evidence-graded HTO taste claims, plus compound → receptor-gene claims from the Guide to PHARMACOLOGY and ChEMBL, validated by SHACL, answering the showcase question "which compounds activate TAS2R38 and which diplotype groups therefore taste them differently".

**Architecture:** Raw sources are committed under `data/raw/kg/` with recorded hashes. Identifier resolution (PubChem → UniChem → ChEBI/ChEMBL/GtoPdb) and Crossref reference resolution run once, online, and write committed caches under `src/kg/`; every converter is then offline and deterministic. Converters under `scripts/kg/` share `scripts/kg/kg_common.py` and the existing `scripts/hto_common.py` (`add_provenance`, namespaces). Outputs are two licence-separated Turtle files under `kg/`, a VoID file, SHACL shapes under `shapes/`, four new competency questions, and KG rows in the metrics table.

**Tech Stack:** Python 3.11 venv at `.venv/` (rdflib 7.6, pytest 9.1, openpyxl 3.1.5, pyshacl 0.40.2), ROBOT 1.9.10 via `make`, network only in marked steps (UniChem, PubChem PUG REST, Crossref, ChEMBL REST, OLS4).

**Spec:** `docs/superpowers/specs/2026-10-15-hto-v2-eswc-design.md` — §4 (revised 2026-11-02) is what this plan implements; §6 items 5 (SHACL) and the cq17 showcase; §10 risks R6, R7.

## Global Constraints

- Everything in plan 1's Global Constraints still holds: 0 ROBOT report violations, every HTO term has label + `IAO:0000115` + `IAO:0000119`, OBO IRIs for terms, `https://w3id.org/hto/data/` for instances, obsolete never delete, commit per task with `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>` as the last line, commits via `git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit`.
- Run everything from the repo root after `source scripts/env.sh` (sets `JAVA`, `PYTHON=.venv/bin/python`). The shell's bare `python` is broken; always use `$PYTHON`.
- **No citation from memory.** Claims re-stated from a database carry evidence type `HTO:0000245 database record`, never `literature`; the only bibliographic text typed by hand is ChemTastesDB's own citation, copied from its readme (`data/raw/kg/ChemTastesDB_readme.pdf`). GtoPdb and ChEMBL are attributed by homepage and version string.
- **Licence split is structural:** ChemTastesDB-derived triples go only to `kg/tastant-chemtastes.ttl` (CC BY 4.0); GtoPdb- and ChEMBL-derived triples go only to `kg/tastant-receptors.ttl` (CC BY-SA 4.0). No converter writes to both.
- **The build never needs the network.** Resolvers (`resolve_compounds.py`, `resolve_references.py`, `chembl_fetch.py`) are run in marked steps and their outputs committed; converters read caches only and fail loudly on a missing cache row rather than fetching.
- ID blocks: claim classes `0000432–0000435` (inside plan 1's `0000430–0000449`), evidence individual `0000245`, properties `0000608–0000613` (inside `0000600–0000649`).
- Unmapped input is an error, not a silent skip: an unknown taste descriptor, an unknown GtoPdb action, an unknown ChEMBL target all exit non-zero listing the offenders.

## Decisions recorded while planning

- **D-K1 Tokenise the `Taste` descriptor, not the `Class taste`.** The coarse class loses the 179 multitaste rows and misfiles 119 "miscellaneous" rows that are chemesthetic (astringent, cooling, pungent). The descriptor has 87 distinct tokens after normalisation; the whole map ships in Task 2 and an unmapped token fails the build.
- **D-K2 Absence is a class, not a negated property.** `HTO:0000432 tastant taste absence claim` ⊑ `taste claim`, with the same `claim compound` / `claim quality` properties; "tasteless"/"neutral" = absence of `HTO:0000110 basic taste quality`. ELK-safe, SPARQL-trivial, and cq19 can find present/absent conflicts.
- **D-K3 Evidence type for database-derived claims is `HTO:0000245 database record` → ECO:0000311 "imported information".** HTO did not read the 145 ChemTastesDB references or the GtoPdb/ChEMBL papers. Saying `literature` would claim exactly the discipline plan 1 enforces. The reference DOIs are still attached as `prov:wasDerivedFrom` so a reader can go to them.
- **D-K4 Compound node policy:** `obo:CHEBI_n` when UniChem knows a ChEBI id for the PubChem CID; else `https://identifiers.org/pubchem.compound:CID`; else a local `https://w3id.org/hto/data/compound/<source>/<id>` node carrying the SMILES. 1,692 ChemTastesDB rows have no CID, so SMILES → PubChem CID runs first. Pointing data at ChEBI class IRIs is the instance-graph convention plan 1 documented (findings §9); `hto.owl` itself stays punning-free.
- **D-K5 Receptor claims are reified like every other claim**, with `claim receptor` → the HGNC gene IRI already imported in plan 1, `ligand action` as the source's own vocabulary word, and potency as (`potency value` xsd:decimal, `potency type` string). Two subclasses (activation / inhibition) carry the semantics the showcase needs; ambiguous actions (allosteric modulator) stay on the parent.
- **D-K6 ChEMBL is restricted to EC50/IC50 rows with a pChEMBL value** (potency, not percent inhibition or ratios) on the 27 human taste-receptor targets. ChEMBL 37 holds 1,421 activities there, 584 molecules, only 19 documents (6 with PubMed ids; the rest patents) — useful breadth, thin provenance, so documents are cited by their ChEMBL report-card IRI plus the PMID or DOI when present.
- **D-K7 SHACL without a reasoner.** `scripts/shacl_check.py` adds the HTO superclass types (`taste claim`, `tastant taste claim`, ...) to a working copy of the data using `rdfs:subClassOf*` from `hto.owl`, then runs pyshacl with `inference="none"`. Shapes target the HTO classes directly. Running owlrl inference over 100k triples would take minutes for no gain.
- **D-K8 One extra ontology axiom for the showcase:** `HTO:0000015 TAS2R38 diplotype ⊑ HTO:0000613 diplotype of gene some HGNC:9584`, added via a new column in `receptor_axioms.tsv` (which already builds with `--input tmp/properties.owl`).
- **D-K9 BitterDB is not used** (CC BY-NC-ND). Plan 4 may still ask the Niv lab for permission for a later release.

## Review Focus

Five input classes the spec implies and that the tasks below pin with a test:

1. **A ChemTastesDB row whose SMILES PubChem resolves to several CIDs** (stereo-ambiguous) must be recorded as `cid_status=ambiguous` and get a local node, never the first CID. → Task 3 `test_ambiguous_smiles_gets_no_cid`.
2. **A taste descriptor token not in the map** (a future ChemTastesDB release adds "chalky") must fail the converter with the token named, not drop the compound. → Task 2 `test_unmapped_token_raises` and Task 5 `test_converter_exits_nonzero_on_unmapped_descriptor`.
3. **A GtoPdb row with several PMIDs (`15603956|20605094`) or none** must yield one `prov:wasDerivedFrom` per PMID, and the GtoPdb ligand page when there are none, so the SHACL minCount holds. → Task 6 `test_multi_pmid_row_derives_from_each` and `test_row_without_pmid_derives_from_gtopdb_page`.
4. **Two ChemTastesDB records sharing one PubChem CID** (14 cases) must produce distinct claim IRIs on the same compound node, not overwrite each other. → Task 5 `test_shared_cid_keeps_both_records_claims`.
5. **A ChEMBL activity whose `standard_relation` is `>` or `<`** is a bound, not a value; `potency type` must say so. → Task 7 `test_bounded_relation_marks_potency_type`.

## File map

| Path | Responsibility | Task |
|---|---|---|
| `requirements.txt` | + openpyxl, pyshacl | 0 |
| `scripts/kg/fetch_sources.sh` | download ChemTastesDB files and GtoPdb CSVs; write `SOURCES.tsv` hashes | 0 |
| `data/raw/kg/ChemTastesDB_*.{xlsx,pdf}`, `data/raw/kg/SOURCES.tsv` | committed raw inputs + provenance | 0 |
| `src/templates/profiles.tsv`, `properties.tsv`, `receptor_axioms.tsv`, `src/external_terms.tsv`, `mappings/hto-eco.sssom.tsv` | ontology additions for KG1 | 1 |
| `scripts/kg/kg_common.py` | paths, agents, licences, compound-node policy, HGNC symbol map, PROV activity | 2 |
| `scripts/kg/descriptors.py`, `src/kg/chemtastes_descriptors.tsv` | tokeniser + descriptor→quality map | 2 |
| `scripts/kg/resolve_compounds.py`, `src/kg/compound_ids.tsv` | PubChem/UniChem resolver + committed cache | 3 |
| `scripts/kg/resolve_references.py`, `src/kg/chemtastes_references.tsv` | Crossref resolver + committed cache | 4 |
| `scripts/kg/chemtastes2rdf.py`, `kg/tastant-chemtastes.ttl`, `docs/kg/chemtastes-gaps.md` | ChemTastesDB → claims | 5 |
| `scripts/kg/gtopdb_extract.py`, `data/raw/kg/gtopdb_taste_*.csv`, `src/kg/receptor_actions.tsv`, `scripts/kg/receptors2rdf.py`, `kg/tastant-receptors.ttl` | GtoPdb → receptor claims | 6 |
| `scripts/kg/chembl_fetch.py`, `src/kg/chembl_targets.tsv`, `data/raw/kg/chembl_activities.json` | ChEMBL → receptor claims (same converter) | 7 |
| `shapes/claims.shacl.ttl`, `scripts/shacl_check.py` | SHACL validation in `make validate` | 8 |
| `queries/cq17–cq20.rq`, `scripts/validate.py` | showcase + KG competency questions | 9 |
| `scripts/metrics.py`, `scripts/kg/void.py`, `kg/void.ttl` | counts and VoID | 9 |
| `kg/README.md`, `README.md`, `docs/findings.md` §10, `docs/kg/chemtastesdb-licence-email.md`, `Makefile` | documentation and wiring | 10 |

---

### Task 0: Dependencies, raw sources, provenance record

**Files:**
- Modify: `requirements.txt`
- Create: `scripts/kg/fetch_sources.sh`, `data/raw/kg/SOURCES.tsv`, `data/raw/kg/ChemTastesDB_database.xlsx`, `data/raw/kg/ChemTastesDB_references.xlsx`, `data/raw/kg/ChemTastesDB_readme.pdf`, `scripts/kg/__init__.py` (empty)
- Test: `tests/test_kg_sources.py`

**Interfaces:**
- Produces: `data/raw/kg/SOURCES.tsv` with columns `file  url  version  licence  retrieved  sha256`; the three ChemTastesDB files at the paths above; `tmp/kg/gtopdb_interactions.csv` and `tmp/kg/gtopdb_ligands.csv` (full downloads, not committed; Task 6 filters them).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_kg_sources.py
"""Raw KG inputs are committed with the hash and licence they were fetched under."""
import csv, hashlib, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "kg"

def rows():
    with open(RAW / "SOURCES.tsv") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))

def test_sources_tsv_lists_the_three_chemtastes_files():
    names = {r["file"] for r in rows()}
    assert {"ChemTastesDB_database.xlsx", "ChemTastesDB_references.xlsx",
            "ChemTastesDB_readme.pdf"} <= names

def test_every_listed_file_exists_with_the_recorded_hash():
    for r in rows():
        path = RAW / r["file"]
        assert path.exists(), f"{r['file']} missing"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == r["sha256"], f"{r['file']}: hash changed since SOURCES.tsv was written"
        assert r["licence"] and r["url"].startswith("https://") and r["version"]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `source scripts/env.sh && $PYTHON -m pytest tests/test_kg_sources.py -q`
Expected: FAIL with `FileNotFoundError` on `SOURCES.tsv`.

- [ ] **Step 3: Add dependencies and the fetch script**

Append to `requirements.txt`:
```
openpyxl>=3.1
pyshacl>=0.26
```
Then `$PYTHON -m pip install -r requirements.txt`.

Create `scripts/kg/fetch_sources.sh`:
```bash
#!/usr/bin/env bash
# Fetch the raw inputs of the Tastant KG and record what was fetched.
# ChemTastesDB files are committed (CC BY 4.0, 0.6 MB). The two GtoPdb CSVs
# (14 MB) land in tmp/kg/ and are filtered to the taste genes by
# scripts/kg/gtopdb_extract.py, whose output is what gets committed.
set -euo pipefail
cd "$(dirname "$0")/../.."
RAW=data/raw/kg; TMP=tmp/kg; mkdir -p "$RAW" "$TMP"
ZEN="https://zenodo.org/api/records/15051366/files"
for f in ChemTastesDB_database.xlsx ChemTastesDB_references.xlsx ChemTastesDB_readme.pdf; do
  curl -sSL --fail --max-time 120 -o "$RAW/$f" "$ZEN/$f/content"
done
curl -sSL --fail --max-time 300 -o "$TMP/gtopdb_interactions.csv" "https://www.guidetopharmacology.org/DATA/interactions.csv"
curl -sSL --fail --max-time 300 -o "$TMP/gtopdb_ligands.csv" "https://www.guidetopharmacology.org/DATA/ligands.csv"
TODAY=$(date +%Y-%m-%d)
{
  printf 'file\turl\tversion\tlicence\tretrieved\tsha256\n'
  for f in ChemTastesDB_database.xlsx ChemTastesDB_references.xlsx ChemTastesDB_readme.pdf; do
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$f" "https://doi.org/10.5281/zenodo.15051366" "2.1 (2025-03-19)" \
      "CC BY 4.0 (Zenodo metadata; readme text contradicts itself, see spec R6)" "$TODAY" "$(shasum -a 256 "$RAW/$f" | cut -d' ' -f1)"
  done
} > "$RAW/SOURCES.tsv"
head -1 "$TMP/gtopdb_interactions.csv"
echo "wrote $RAW/SOURCES.tsv"
```
`chmod +x scripts/kg/fetch_sources.sh`; create empty `scripts/kg/__init__.py`.

- [ ] **Step 4: Fetch (network)**

Run: `bash scripts/kg/fetch_sources.sh`
Expected: prints the GtoPdb version line (`"# GtoPdb Version: 2026.3.1 - published: 2026-10-12"` or newer) and `wrote data/raw/kg/SOURCES.tsv`. If the GtoPdb version differs from 2026.3.1, note the version in the ledger; Task 6 reads it from the file header, nothing is hardcoded.

- [ ] **Step 5: Run the test to verify it passes**

Run: `$PYTHON -m pytest tests/test_kg_sources.py -q`
Expected: 2 passed.

- [ ] **Step 6: Commit**

```bash
git add requirements.txt scripts/kg/fetch_sources.sh scripts/kg/__init__.py data/raw/kg tests/test_kg_sources.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "kg: fetch ChemTastesDB v2.1 and GtoPdb sources, record hashes and licences

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 1: Ontology additions for KG1

**Files:**
- Modify: `src/templates/profiles.tsv` (+5 rows), `src/templates/properties.tsv` (+6 rows, 1 domain change), `src/templates/receptor_axioms.tsv` (+1 column, +1 row), `src/external_terms.tsv` (+ECO:0000311), `mappings/hto-eco.sssom.tsv` (+1 row), `scripts/hto_common.py` (EVIDENCE map), `tests/test_profiles_ontology.py` (VOCABULARY), `docs/qa/metrics.md` (regenerated)
- Test: `tests/test_kg_ontology.py`

**Interfaces:**
- Produces (used by every later task): classes `HTO:0000432 tastant taste absence claim`, `HTO:0000433 receptor ligand claim`, `HTO:0000434 receptor activation claim`, `HTO:0000435 receptor inhibition claim`; individual `HTO:0000245 database record` (type `HTO:0000240`); properties `HTO:0000608 canonical SMILES` (data), `HTO:0000609 claim receptor` (object, range SO:0000704), `HTO:0000610 ligand action` (data), `HTO:0000611 potency value` (data), `HTO:0000612 potency type` (data), `HTO:0000613 diplotype of gene` (object); `HTO:0000602 claim quality` domain widened to `HTO:0000440`; `EVIDENCE["database record"] == "0000245"`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_kg_ontology.py
"""The ontology terms the Tastant KG needs: absence and receptor claims, the
database-record evidence type, the showcase axiom."""
import pathlib, rdflib
from rdflib.namespace import OWL, RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"; OBO = "http://purl.obolibrary.org/obo/"
def T(l): return rdflib.URIRef(HTO + l)
def graph():
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml"); return g

def test_absence_and_receptor_claim_classes_sit_under_taste_claim():
    g = graph()
    for l in ("0000432", "0000433"):
        assert (T(l), RDFS.subClassOf, T("0000440")) in g, l
    for l in ("0000434", "0000435"):
        assert (T(l), RDFS.subClassOf, T("0000433")) in g, l
    assert (T("0000432"), RDFS.label, rdflib.Literal("tastant taste absence claim")) in g
    assert (T("0000434"), RDFS.label, rdflib.Literal("receptor activation claim")) in g

def test_database_record_is_a_fifth_evidence_type_mapped_to_eco_imported_information():
    g = graph()
    assert (T("0000245"), RDF.type, T("0000240")) in g
    assert (rdflib.URIRef(OBO + "ECO_0000311"), RDFS.label, None) in g
    m = rdflib.Graph(); m.parse(ROOT / "mappings" / "mappings.ttl", format="turtle")
    skos = rdflib.Namespace("http://www.w3.org/2004/02/skos/core#")
    assert (T("0000245"), skos.closeMatch, rdflib.URIRef(OBO + "ECO_0000311")) in m

def test_receptor_claim_properties_are_typed_with_domains():
    g = graph()
    expect = {"0000608": (OWL.DatatypeProperty, None),
              "0000609": (OWL.ObjectProperty, T("0000433")),
              "0000610": (OWL.DatatypeProperty, T("0000433")),
              "0000611": (OWL.DatatypeProperty, T("0000433")),
              "0000612": (OWL.DatatypeProperty, T("0000433")),
              "0000613": (OWL.ObjectProperty, T("0000027"))}
    for l, (kind, dom) in expect.items():
        assert set(g.objects(T(l), RDF.type)) == {kind}, l
        assert set(g.objects(T(l), RDFS.domain)) == ({dom} if dom else set()), l
    assert set(g.objects(T("0000609"), RDFS.range)) == {rdflib.URIRef(OBO + "SO_0000704")}
    assert set(g.objects(T("0000602"), RDFS.domain)) == {T("0000440")}

def test_tas2r38_diplotype_is_a_diplotype_of_the_tas2r38_gene():
    g = graph()
    found = False
    for r in g.objects(T("0000015"), RDFS.subClassOf):
        if (r, OWL.onProperty, T("0000613")) in g and \
           (r, OWL.someValuesFrom, rdflib.URIRef("https://identifiers.org/hgnc/9584")) in g:
            found = True
    assert found, "HTO:0000015 lacks 'diplotype of gene some TAS2R38'"

def test_evidence_map_knows_database_record():
    import sys; sys.path.insert(0, str(ROOT / "scripts"))
    from hto_common import EVIDENCE
    assert EVIDENCE["database record"] == "0000245"
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_kg_ontology.py -q`
Expected: 5 failed (classes, individual, properties, axiom, EVIDENCE key all absent).

- [ ] **Step 3: Add the template rows**

Append to `src/templates/profiles.tsv` (tab-separated; columns `ID LABEL TYPE SC% group-status group-diplotype rank definition definition-source deprecated`; leave the three slot columns empty):
```
HTO:0000245	database record	HTO:0000240					Evidence consisting of a record in a curated third-party database, re-stated by HTO without re-reading the primary source the database cites.	HTO:0000000	
HTO:0000432	tastant taste absence claim	owl:Class	HTO:0000440				A taste claim that a chemical entity does not elicit a perceptual taste quality under the conditions of the cited observation; the quality named by claim quality is the one found absent.	HTO:0000000	
HTO:0000433	receptor ligand claim	owl:Class	HTO:0000440				A taste claim that a chemical entity binds to or modulates the product of a taste receptor or chemesthetic sensor gene, as observed in a cited assay.	HTO:0000000	
HTO:0000434	receptor activation claim	owl:Class	HTO:0000433				A receptor ligand claim in which the chemical entity activates the receptor (agonist, activator).	HTO:0000000	
HTO:0000435	receptor inhibition claim	owl:Class	HTO:0000433				A receptor ligand claim in which the chemical entity inhibits the receptor (antagonist, channel blocker, inhibitor).	HTO:0000000	
```
Append to `src/templates/properties.tsv` (columns `ID LABEL TYPE DOMAIN RANGE definition source deprecated`):
```
HTO:0000608	canonical SMILES	owl:DataProperty	CHEBI:24431		The canonical SMILES string of a chemical entity as given by the source database.	HTO:0000000	
HTO:0000609	claim receptor	owl:ObjectProperty	HTO:0000433	SO:0000704	Relates a receptor ligand claim to the gene whose product the chemical entity acts on.	HTO:0000000	
HTO:0000610	ligand action	owl:DataProperty	HTO:0000433		The action word the source database assigns to the ligand at the receptor, for example agonist, antagonist, activator, channel blocker, allosteric modulator.	HTO:0000000	
HTO:0000611	potency value	owl:DataProperty	HTO:0000433		A negative log molar potency or affinity reported by the source, for example a pEC50 of 5.68.	HTO:0000000	
HTO:0000612	potency type	owl:DataProperty	HTO:0000433		The measure the potency value expresses, for example pEC50, pIC50, pKi; suffixed (bound) when the source reports an inequality.	HTO:0000000	
HTO:0000613	diplotype of gene	owl:ObjectProperty	HTO:0000027	SO:0000704	Relates a taste receptor diplotype to the gene whose two haplotypes it records.	HTO:0000000	
```
In the `HTO:0000602` row change the DOMAIN cell from `HTO:0000430` to `HTO:0000440` and the definition to `Relates a tastant taste claim or a tastant taste absence claim to the perceptual taste quality it is about.`

In `src/templates/receptor_axioms.tsv` add a column after `SC HTO:0000062 some %` with header `SC HTO:0000613 some %` (template row cell identical), empty for every existing row, and append:
```
HTO:0000015	owl:Class			HGNC:9584	PMID:12595690	The TAS2R38 diplotype records two TAS2R38 haplotypes; this axiom lets a query walk from a receptor to the genotype groups defined on it.
```
(Check the existing column order with `head -2 src/templates/receptor_axioms.tsv` and place the new value in the new column; the citation column is the `>A IAO:0000119` one already used by the other rows — PMID:12595690 is already in `docs/verified-citations.tsv`.)

Append to `src/external_terms.tsv`: `ECO:0000311	eco	imported information: evidence type of claims re-stated from a curated database`.
Append to `mappings/hto-eco.sssom.tsv`:
```
HTO:0000245	database record	skos:closeMatch	ECO:0000311	imported information	semapv:ManualMappingCuration	A claim copied from a curated database (ChemTastesDB, GtoPdb, ChEMBL) whose primary sources HTO did not re-read.
```
In `scripts/hto_common.py` add `"database record": "0000245"` to `EVIDENCE`. In `tests/test_profiles_ontology.py` add `"0000245"` to `VOCABULARY["0000240"]`.

- [ ] **Step 4: Rebuild imports (network) and the ontology**

Run: `$PYTHON scripts/build_imports.py && make build report && $PYTHON scripts/mappings2rdf.py`
Expected: imports log ends `wrote src/imports/hto_imports.ttl (111 terms)`; build completes; `report` prints 0 violations.

- [ ] **Step 5: Run the tests**

Run: `$PYTHON -m pytest tests/test_kg_ontology.py tests/test_profiles_ontology.py tests/test_mappings.py tests/test_imports.py -q -k "not network"`
Expected: all pass. Then `make metrics` to refresh `docs/qa/metrics.md` (active classes 107, named individuals 31).

- [ ] **Step 6: Full suite and commit**

Run: `$PYTHON -m pytest -q -k "not network"`
Expected: all pass (≈104).
```bash
git add src/templates src/external_terms.tsv src/imports/hto_imports.ttl mappings hto.owl hto.obo hto.json scripts/hto_common.py tests docs/qa/metrics.md
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "feat: absence and receptor-ligand claim classes, database-record evidence (ECO:0000311), diplotype-of-gene axiom for the showcase query

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 2: KG common module, descriptor tokeniser and map

**Files:**
- Create: `scripts/kg/kg_common.py`, `scripts/kg/descriptors.py`, `src/kg/chemtastes_descriptors.tsv`
- Test: `tests/test_kg_descriptors.py`

**Interfaces:**
- Produces `kg_common`: `KG, RAW, SRC` paths; `OBOINOWL, VOID` namespaces; `PUBCHEM = "https://identifiers.org/pubchem.compound:"`, `CHEMBL_CPD = "https://identifiers.org/chembl.compound:"`; `CC_BY, CC_BY_SA, CHEMTASTES_DOI` URIRefs; `DATABASE_RECORD = "0000245"`; `AGENTS: dict[str, URIRef]` with keys `chemtastesdb`, `gtopdb`, `chembl`; `describe_agents(g)`; `hgnc_by_symbol() -> dict[str, URIRef]`; `load_ids(path) -> dict[str, dict]`; `compound_node(key, ids, fallback_cid="") -> URIRef`; `new_activity(g, script, curator, used) -> URIRef`; `bind_kg(g)`.
- Produces `descriptors`: `tokenise(taste: str) -> list[str]`; `load_map(path=SRC/"chemtastes_descriptors.tsv") -> dict[str, tuple[str, str]]` (token → (polarity, quality_local or "")); `classify(taste, mapping) -> set[tuple[str, str]]` of (quality_local, polarity) excluding `skip`; raises `UnmappedDescriptor(token)`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_kg_descriptors.py
import pathlib, sys, openpyxl, pytest
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
from descriptors import tokenise, load_map, classify, UnmappedDescriptor  # noqa: E402

def test_tokeniser_splits_on_separators_and_strips_codes_and_intensifiers():
    assert tokenise("Sweet(2); Slightly sweet") == ["sweet", "sweet"]
    assert tokenise("Sweet/Bitter") == ["sweet", "bitter"]
    assert tokenise("Heating, pungent, and tingling") == ["heating", "pungent", "tingling"]
    assert tokenise("Sour > Astringent > Umami > Bitter") == ["sour", "astringent", "umami", "bitter"]
    assert tokenise("Bitter with sweet aftertaste") == ["bitter", "sweet aftertaste"]
    assert tokenise("Umami (neutral); Umami(6.0)") == ["umami", "umami"]
    assert tokenise("Non-sweet (menthol)") == ["non-sweet", "menthol"]

def test_classify_turns_tokens_into_quality_polarity_pairs():
    m = load_map()
    assert classify("Sweet/Bitter", m) == {("0000111", "present"), ("0000114", "present")}
    assert classify("Non-sweet; Bitter", m) == {("0000111", "absent"), ("0000114", "present")}
    assert classify("Tasteless", m) == {("0000110", "absent")}
    assert classify("Cooling", m) == {("0000143", "present")}
    assert classify("Non-sweet (menthol)", m) == {("0000111", "absent")}   # menthol is skipped

def test_unmapped_token_raises():
    with pytest.raises(UnmappedDescriptor) as e:
        classify("Chalky", load_map())
    assert "chalky" in str(e.value)

def test_every_descriptor_in_the_shipped_spreadsheet_is_mapped():
    """The map is complete for ChemTastesDB v2.1; a new release that adds a
    token fails here before it fails the converter."""
    wb = openpyxl.load_workbook(ROOT / "data/raw/kg/ChemTastesDB_database.xlsx", read_only=True)
    ws = wb.worksheets[0]; rows = ws.iter_rows(values_only=True); next(rows)
    m = load_map(); unmapped = set()
    for r in rows:
        if r[0] is None: continue
        for tok in tokenise(str(r[5])):
            if tok not in m: unmapped.add(tok)
    assert not unmapped, sorted(unmapped)

def test_common_compound_node_policy():
    from kg_common import compound_node, PUBCHEM
    ids = {"chemtastes:0001": {"cid": "320930", "chebi": "CHEBI:5660"},
           "chemtastes:0002": {"cid": "126862", "chebi": ""},
           "chemtastes:0003": {"cid": "", "chebi": ""}}
    assert str(compound_node("chemtastes:0001", ids)) == "http://purl.obolibrary.org/obo/CHEBI_5660"
    assert str(compound_node("chemtastes:0002", ids)) == PUBCHEM + "126862"
    assert str(compound_node("chemtastes:0003", ids)) == "https://w3id.org/hto/data/compound/chemtastes/0003"
    assert str(compound_node("gtopdb:12496", {}, fallback_cid="4813")) == PUBCHEM + "4813"
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_kg_descriptors.py -q`
Expected: `ModuleNotFoundError: No module named 'descriptors'`.

- [ ] **Step 3: Write `scripts/kg/kg_common.py`**

```python
#!/usr/bin/env python3
"""Shared pieces for the KG converters under scripts/kg/: paths, source agents
and licences, the compound-node policy (D-K4), the HGNC symbol map, and the
PROV activity writer. Converters import hto_common through this module."""
from __future__ import annotations
import csv, pathlib, sys
from rdflib import Graph, Literal, Namespace, URIRef, RDF, RDFS
from rdflib.namespace import DCTERMS, FOAF, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from hto_common import EX, OBO, PROV, ROOT, bind_all, hto  # noqa: E402,F401

KG = ROOT / "kg"
RAW = ROOT / "data" / "raw" / "kg"
SRC = ROOT / "src" / "kg"
OBOINOWL = Namespace("http://www.geneontology.org/formats/oboInOwl#")
VOID = Namespace("http://rdfs.org/ns/void#")
PUBCHEM = "https://identifiers.org/pubchem.compound:"
CHEMBL_CPD = "https://identifiers.org/chembl.compound:"
CC_BY = URIRef("https://creativecommons.org/licenses/by/4.0/")
CC_BY_SA = URIRef("https://creativecommons.org/licenses/by-sa/4.0/")
CC_BY_SA_3 = URIRef("https://creativecommons.org/licenses/by-sa/3.0/")
CHEMTASTES_DOI = URIRef("https://doi.org/10.5281/zenodo.15051366")
CHEMTASTES_PAPER = URIRef("https://doi.org/10.1016/j.fochms.2022.100090")
GTOPDB_HOME = URIRef("https://www.guidetopharmacology.org/")
CHEMBL_HOME = URIRef("https://www.ebi.ac.uk/chembl/")
DATABASE_RECORD = "0000245"
# Copied from data/raw/kg/ChemTastesDB_readme.pdf, "CONDITIONS", reference 1.
CHEMTASTES_CITATION = ("Rojas, C., Ballabio, D., Pacheco Sarmiento, K., Pacheco Jaramillo, E., Mendoza, M., "
                       "& García, F. (2022). ChemTastesDB: A curated database of molecular tastants. "
                       "Food Chemistry: Molecular Sciences, 4, 100090. https://doi.org/10.1016/j.fochms.2022.100090")

AGENTS = {"chemtastesdb": EX["agent/chemtastesdb"], "gtopdb": EX["agent/gtopdb"], "chembl": EX["agent/chembl"]}
_AGENT_META = {
    "chemtastesdb": ("ChemTastesDB", CHEMTASTES_DOI, CC_BY),
    "gtopdb": ("IUPHAR/BPS Guide to PHARMACOLOGY", GTOPDB_HOME, CC_BY_SA),
    "chembl": ("ChEMBL", CHEMBL_HOME, CC_BY_SA_3),
}


def describe_agents(g: Graph, keys=("chemtastesdb", "gtopdb", "chembl")) -> None:
    for k in keys:
        name, home, lic = _AGENT_META[k]; a = AGENTS[k]
        g.add((a, RDF.type, PROV.Agent)); g.add((a, FOAF.name, Literal(name)))
        g.add((a, FOAF.homepage, home)); g.add((a, DCTERMS.license, lic))
    if "chemtastesdb" in keys:
        g.add((AGENTS["chemtastesdb"], DCTERMS.bibliographicCitation, Literal(CHEMTASTES_CITATION)))


def hgnc_by_symbol() -> dict[str, URIRef]:
    """Gene symbol -> identifiers.org IRI, from the labels plan 1 imported."""
    g = Graph(); g.parse(ROOT / "src" / "imports" / "hto_imports.ttl", format="turtle")
    return {str(l): s for s, l in g.subject_objects(RDFS.label)
            if str(s).startswith("https://identifiers.org/hgnc/")}


def load_ids(path: pathlib.Path = SRC / "compound_ids.tsv") -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path) as fh:
        return {r["key"]: r for r in csv.DictReader(fh, delimiter="\t")}


def compound_node(key: str, ids: dict[str, dict], fallback_cid: str = "") -> URIRef:
    """D-K4: ChEBI class IRI if known, else PubChem IRI, else a local node."""
    row = ids.get(key, {})
    chebi = (row.get("chebi") or "").strip()
    cid = (row.get("cid") or "").strip() or fallback_cid.strip()
    if chebi:
        return OBO[chebi.replace(":", "_")]
    if cid.isdigit():
        return URIRef(PUBCHEM + cid)
    source, local = key.split(":", 1)
    return EX[f"compound/{source}/{local}"]


def new_activity(g: Graph, script: str, curator: URIRef | None, used: list[URIRef]) -> URIRef:
    act = EX[f"activity/{script}"]
    g.add((act, RDF.type, PROV.Activity))
    if curator is not None:
        g.add((act, PROV.wasAssociatedWith, curator))
    for u in used:
        g.add((act, PROV.used, u))
    return act


def bind_kg(g: Graph) -> None:
    bind_all(g); g.bind("oboInOwl", OBOINOWL); g.bind("void", VOID); g.bind("foaf", FOAF); g.bind("xsd", XSD)
```

- [ ] **Step 4: Write `scripts/kg/descriptors.py`**

```python
#!/usr/bin/env python3
"""Turn a ChemTastesDB `Taste` descriptor into HTO (quality, polarity) pairs.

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
```

- [ ] **Step 5: Write the map `src/kg/chemtastes_descriptors.tsv`**

Tab-separated, header `descriptor	polarity	quality	note`. Quality CURIEs: sweetness HTO:0000111, sourness 0000112, saltiness 0000113, bitterness 0000114, umami 0000115, basic taste quality 0000110, kokumi 0000122, metallic 0000123, astringency 0000141, pungency 0000142, cooling 0000143, tingling 0000144, warming 0000163.

```
descriptor	polarity	quality	note
bitter	present	HTO:0000114	
sweet	present	HTO:0000111	
umami	present	HTO:0000115	
sour	present	HTO:0000112	
salty	present	HTO:0000113	
sourness	present	HTO:0000112	
acid	present	HTO:0000112	
sweetish	present	HTO:0000111	
bitter aftertaste	present	HTO:0000114	temporal detail dropped; the quality is still bitterness
sweet aftertaste	present	HTO:0000111	temporal detail dropped
bitter (repugnant off-taste)	present	HTO:0000114	
repugnant off-taste	skip		hedonic remark, not a quality
msg-like	present	HTO:0000115	
like msg	present	HTO:0000115	
brothy	present	HTO:0000115	
brothy taste	present	HTO:0000115	
umami-like	present	HTO:0000115	
delicious taste	present	HTO:0000115	the paper's gloss of umami
umami increased	skip		modulation of another stimulus, not the compound's own taste
umami-enhancing	skip		modulation, not a taste
astringent	present	HTO:0000141	
pungent	present	HTO:0000142	
burning	present	HTO:0000142	
hot burning	present	HTO:0000142	
acrid	present	HTO:0000142	
heating	present	HTO:0000163	
cooling	present	HTO:0000143	
tingling	present	HTO:0000144	
kokumi	present	HTO:0000122	
metallic	present	HTO:0000123	
non-sweet	absent	HTO:0000111	
not-sweet	absent	HTO:0000111	
lacking sweet	absent	HTO:0000111	
non-bitter	absent	HTO:0000114	
tasteless	absent	HTO:0000110	absence of every basic taste
neutral	absent	HTO:0000110	
tastelessness	absent	HTO:0000110	
sulphurous	skip		odour descriptor
menthol	skip		odour descriptor
like fresh walnut	skip		flavour, not a taste quality
aniline- or hydrocarbon-like	skip		odour descriptor
```
Then run the completeness test and add any token it lists (the inventory on 2026-11-02 gave 87 tokens before intensifier stripping; the list above covers the normalised set — rows for tokens the test still reports must be added with a polarity decision noted in the `note` column and in the ledger).

- [ ] **Step 6: Run the tests**

Run: `$PYTHON -m pytest tests/test_kg_descriptors.py -q`
Expected: 5 passed. If `test_every_descriptor_in_the_shipped_spreadsheet_is_mapped` lists tokens, add them to the TSV (never to the tokeniser's skip logic) and re-run.

- [ ] **Step 7: Commit**

```bash
git add scripts/kg/kg_common.py scripts/kg/descriptors.py src/kg/chemtastes_descriptors.tsv tests/test_kg_descriptors.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "kg: shared KG module, ChemTastesDB descriptor tokeniser and complete descriptor→quality map

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 3: Compound identifier resolver and cache

**Files:**
- Create: `scripts/kg/resolve_compounds.py`, `src/kg/compound_ids.tsv` (generated, committed)
- Test: `tests/test_kg_resolve_compounds.py`

**Interfaces:**
- Consumes: `data/raw/kg/ChemTastesDB_database.xlsx` (Task 0).
- Produces: `src/kg/compound_ids.tsv` with columns `key name cid cid_status chebi chembl gtopdb inchikey`; `cid_status ∈ {db, smiles, ambiguous, none}`; keys `chemtastes:<4-digit id>`, later `gtopdb:<ligand id>` (Task 6) and `chembl:<molecule id>` (Task 7). Functions: `read_chemtastes(xlsx) -> list[dict]` (keys `id, key, name, cid, cas, smiles, taste, cls, refs`); `pubchem_cids_for_smiles(smiles, http) -> list[str]`; `unichem(kind, value, http) -> dict` (`kind` is `"sourceID"` for a PubChem CID or `"inchikey"`); `resolve(rows, cache, http, sleep) -> dict` where each row is `{"key","name","cid","smiles","inchikey"}`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_kg_resolve_compounds.py
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
import resolve_compounds as rc  # noqa: E402

def fake_http(responses):
    """responses: list of (status, body) consumed in call order; records calls."""
    calls = []
    def http(url, data=None, headers=None):
        calls.append((url, data))
        return responses.pop(0)
    http.calls = calls
    return http

UNICHEM_HIT = json.dumps({"compounds": [{"standardInchiKey": "AIONOLUJZLIMTK-AWEZNQCLSA-N",
    "sources": [{"id": 1, "compoundId": "CHEMBL399121"}, {"id": 7, "compoundId": "CHEBI:28230"}, {"id": 22, "compoundId": "72281"}]}]})

def test_read_chemtastes_normalises_ids_and_star_cells():
    rows = rc.read_chemtastes(ROOT / "data/raw/kg/ChemTastesDB_database.xlsx")
    assert len(rows) == 4075
    first = rows[0]
    assert first["key"] == "chemtastes:0001" and first["cid"] == "320930" and first["cls"] == "Sweetness"
    starred = [r for r in rows if r["id"].rstrip("*^ ") == "3220"][0]
    assert starred["key"] == "chemtastes:3220" and starred["cid"] == "" and starred["cas"] == ""

def test_row_with_cid_goes_straight_to_unichem():
    http = fake_http([(200, UNICHEM_HIT)])
    out = rc.resolve([{"key": "chemtastes:0001", "name": "hesperetin", "cid": "72281", "smiles": "x", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    r = out["chemtastes:0001"]
    assert (r["cid"], r["cid_status"], r["chebi"], r["chembl"], r["inchikey"]) == \
           ("72281", "db", "CHEBI:28230", "CHEMBL399121", "AIONOLUJZLIMTK-AWEZNQCLSA-N")
    assert len(http.calls) == 1 and "unichem" in http.calls[0][0]

def test_row_without_cid_resolves_smiles_first():
    http = fake_http([(200, "1366\n"), (200, UNICHEM_HIT)])
    out = rc.resolve([{"key": "chemtastes:3217", "name": "x", "cid": "", "smiles": "NC1(CCCC1)C(O)=O", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    assert out["chemtastes:3217"]["cid"] == "1366" and out["chemtastes:3217"]["cid_status"] == "smiles"
    assert "pubchem" in http.calls[0][0]

def test_ambiguous_smiles_gets_no_cid():
    """Review focus 1: several CIDs for one SMILES is not a match."""
    http = fake_http([(200, "1366\n2901\n")])
    out = rc.resolve([{"key": "chemtastes:9999", "name": "x", "cid": "", "smiles": "C", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    assert out["chemtastes:9999"]["cid"] == "" and out["chemtastes:9999"]["cid_status"] == "ambiguous"
    assert len(http.calls) == 1

def test_pubchem_404_means_none():
    http = fake_http([(404, "Status: 404")])
    out = rc.resolve([{"key": "chemtastes:9998", "name": "x", "cid": "", "smiles": "C", "inchikey": ""}],
                     cache={}, http=http, sleep=0)
    assert out["chemtastes:9998"]["cid_status"] == "none"

def test_cached_rows_are_not_refetched():
    http = fake_http([])
    cache = {"chemtastes:0001": {"key": "chemtastes:0001", "name": "n", "cid": "72281", "cid_status": "db",
                                 "chebi": "CHEBI:28230", "chembl": "", "gtopdb": "", "inchikey": ""}}
    out = rc.resolve([{"key": "chemtastes:0001", "name": "n", "cid": "72281", "smiles": "", "inchikey": ""}],
                     cache=cache, http=http, sleep=0)
    assert out["chemtastes:0001"]["chebi"] == "CHEBI:28230" and http.calls == []

def test_inchikey_rows_use_the_inchikey_route():
    http = fake_http([(200, UNICHEM_HIT)])
    out = rc.resolve([{"key": "chembl:CHEMBL399121", "name": "", "cid": "", "smiles": "", "inchikey": "AIONOLUJZLIMTK-AWEZNQCLSA-N"}],
                     cache={}, http=http, sleep=0)
    assert out["chembl:CHEMBL399121"]["cid"] == "72281" and out["chembl:CHEMBL399121"]["chebi"] == "CHEBI:28230"
    assert b'"inchikey"' in http.calls[0][1]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_kg_resolve_compounds.py -q`
Expected: `ModuleNotFoundError: No module named 'resolve_compounds'`.

- [ ] **Step 3: Write `scripts/kg/resolve_compounds.py`**

```python
#!/usr/bin/env python3
"""Resolve compound identifiers for the Tastant KG into src/kg/compound_ids.tsv.

Keys: chemtastes:<id>, gtopdb:<ligand id>, chembl:<molecule id>. A row with a
PubChem CID goes to UniChem (ChEBI, ChEMBL, GtoPdb, InChIKey); a row with only a
SMILES asks PubChem PUG REST for the CID first; a row with only an InChIKey
goes to UniChem by InChIKey. One CID for one SMILES is a match, several is
`ambiguous` (D-K4, review focus 1). Every HTTP call goes through one `http`
callable so tests inject a fake; the cache is the committed output and rows
already in it are never refetched, so the run resumes after interruption."""
from __future__ import annotations
import argparse, csv, json, pathlib, sys, time, urllib.error, urllib.parse, urllib.request
import openpyxl
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import RAW, SRC  # noqa: E402

COLUMNS = ["key", "name", "cid", "cid_status", "chebi", "chembl", "gtopdb", "inchikey"]
UNICHEM = "https://www.ebi.ac.uk/unichem/api/v1/compounds"
PUBCHEM_SMILES = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/cids/TXT"
UA = {"User-Agent": "HTO-kg/0.1 (https://github.com/sunchang0124/human_taste_ontology)"}
SOURCE_SLOT = {7: "chebi", 1: "chembl", 4: "gtopdb"}


def http_default(url: str, data: bytes | None = None, headers: dict | None = None) -> tuple[int, str]:
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})},
                                 method="POST" if data is not None else "GET")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code == 404 or attempt == 2:
                return e.code, e.read().decode(errors="replace")
            time.sleep(2 * (attempt + 1))
        except urllib.error.URLError:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    return 599, ""


def read_chemtastes(xlsx: pathlib.Path) -> list[dict]:
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    ws = wb.worksheets[0]
    it = ws.iter_rows(values_only=True); next(it)
    rows = []
    for r in it:
        if r[0] is None:
            continue
        raw_id = str(r[0]).strip()
        digits = raw_id.rstrip("*^ ").strip()
        def cell(i):
            v = "" if r[i] is None else str(r[i]).strip()
            return "" if v == "*" else v
        rows.append({"id": raw_id, "key": f"chemtastes:{digits.zfill(4)}", "name": cell(1),
                     "cid": cell(2), "cas": cell(3), "smiles": cell(4), "taste": cell(5),
                     "cls": cell(6), "refs": cell(7)})
    return rows


def pubchem_cids_for_smiles(smiles: str, http=http_default) -> list[str]:
    body = urllib.parse.urlencode({"smiles": smiles}).encode()
    status, text = http(PUBCHEM_SMILES, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        return []
    return [l.strip() for l in text.splitlines() if l.strip() and l.strip() != "0"]


def unichem(kind: str, value: str, http=http_default) -> dict:
    payload = {"type": kind, "compound": str(value)}
    if kind == "sourceID":
        payload["sourceID"] = 22                      # 22 = PubChem in UniChem
    status, text = http(UNICHEM, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    out = {"cid": "", "chebi": "", "chembl": "", "gtopdb": "", "inchikey": ""}
    if status != 200:
        return out
    comps = (json.loads(text) or {}).get("compounds") or []
    if not comps:
        return out
    c = comps[0]
    out["inchikey"] = c.get("standardInchiKey") or ""
    for s in c.get("sources", []):
        cid_ = str(s.get("compoundId", ""))
        if s.get("id") == 22 and not out["cid"]:
            out["cid"] = cid_
        slot = SOURCE_SLOT.get(s.get("id"))
        if slot and not out[slot]:
            out[slot] = cid_ if slot != "chebi" or cid_.startswith("CHEBI:") else f"CHEBI:{cid_}"
    return out


def resolve(rows: list[dict], cache: dict[str, dict], http=http_default, sleep: float = 0.25) -> dict[str, dict]:
    out = dict(cache)
    for row in rows:
        key = row["key"]
        if key in out:
            continue
        rec = {"key": key, "name": row.get("name", ""), "cid": (row.get("cid") or "").strip(),
               "cid_status": "", "chebi": "", "chembl": "", "gtopdb": "", "inchikey": (row.get("inchikey") or "")}
        if rec["cid"].isdigit():
            rec["cid_status"] = "db"
        elif row.get("smiles"):
            cids = pubchem_cids_for_smiles(row["smiles"], http); time.sleep(sleep)
            if len(cids) == 1:
                rec["cid"], rec["cid_status"] = cids[0], "smiles"
            else:
                rec["cid"], rec["cid_status"] = "", ("ambiguous" if len(cids) > 1 else "none")
        else:
            rec["cid_status"] = "none"
        if rec["cid"]:
            u = unichem("sourceID", rec["cid"], http); time.sleep(sleep)
        elif rec["inchikey"]:
            u = unichem("inchikey", rec["inchikey"], http); time.sleep(sleep)
            if u["cid"]:
                rec["cid"], rec["cid_status"] = u["cid"], "inchikey"
        else:
            u = {}
        for k in ("chebi", "chembl", "gtopdb"):
            rec[k] = u.get(k, "")
        rec["inchikey"] = rec["inchikey"] or u.get("inchikey", "")
        out[key] = rec
    return out


def load_cache(path: pathlib.Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path) as fh:
        return {r["key"]: r for r in csv.DictReader(fh, delimiter="\t")}


def save_cache(path: pathlib.Path, cache: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for k in sorted(cache):
            w.writerow(cache[k])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chemtastes", type=pathlib.Path, help="ChemTastesDB_database.xlsx")
    ap.add_argument("--gtopdb-ligands", type=pathlib.Path, help="filtered GtoPdb ligands CSV (Task 6)")
    ap.add_argument("--chembl", type=pathlib.Path, help="chembl_activities.json (Task 7)")
    ap.add_argument("--cache", type=pathlib.Path, default=SRC / "compound_ids.tsv")
    ap.add_argument("--sleep", type=float, default=0.25)
    ap.add_argument("--checkpoint", type=int, default=100, help="save every N new rows")
    a = ap.parse_args()
    rows: list[dict] = []
    if a.chemtastes:
        rows += [{"key": r["key"], "name": r["name"], "cid": r["cid"], "smiles": r["smiles"], "inchikey": ""}
                 for r in read_chemtastes(a.chemtastes)]
    if a.gtopdb_ligands:
        with open(a.gtopdb_ligands, newline="") as fh:
            next(fh)                                   # "# GtoPdb Version" comment line
            for r in csv.DictReader(fh):
                rows.append({"key": f"gtopdb:{r['Ligand ID']}", "name": r["Name"], "cid": r.get("PubChem CID", ""),
                             "smiles": r.get("SMILES", ""), "inchikey": r.get("InChIKey", "")})
    if a.chembl:
        d = json.loads(a.chembl.read_text())
        for mid, m in d["molecules"].items():
            rows.append({"key": f"chembl:{mid}", "name": m.get("pref_name") or "", "cid": "",
                         "smiles": "", "inchikey": m.get("inchikey") or ""})
    cache = load_cache(a.cache)
    todo = [r for r in rows if r["key"] not in cache]
    print(f"{len(rows)} rows, {len(todo)} to resolve", file=sys.stderr)
    for i in range(0, len(todo), a.checkpoint):
        cache = resolve(todo[i:i + a.checkpoint], cache, sleep=a.sleep)
        save_cache(a.cache, cache)
        print(f"  {min(i + a.checkpoint, len(todo))}/{len(todo)}", file=sys.stderr)
    save_cache(a.cache, cache)
    statuses = {}
    for r in cache.values():
        statuses[r["cid_status"]] = statuses.get(r["cid_status"], 0) + 1
    print(f"wrote {a.cache}: {len(cache)} rows; cid_status {statuses}; "
          f"chebi {sum(1 for r in cache.values() if r['chebi'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run the tests**

Run: `$PYTHON -m pytest tests/test_kg_resolve_compounds.py -q`
Expected: 7 passed.

- [ ] **Step 5: Resolve ChemTastesDB (network, ~20 min, resumable)**

Run in the background: `$PYTHON scripts/kg/resolve_compounds.py --chemtastes data/raw/kg/ChemTastesDB_database.xlsx > tmp/resolve_chemtastes.log 2>&1`
Expected (tail of log): `wrote src/kg/compound_ids.tsv: 4075 rows; cid_status {...}` with `db` ≈ 2383, and a ChEBI count in the low thousands. Record the exact numbers in the ledger; they go into findings §10 in Task 10. If the run is interrupted, re-running resumes from the cache.

- [ ] **Step 6: Commit**

```bash
git add scripts/kg/resolve_compounds.py src/kg/compound_ids.tsv tests/test_kg_resolve_compounds.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "kg: PubChem/UniChem compound resolver with committed cache for the 4075 ChemTastesDB records

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 4: Crossref reference resolver

**Files:**
- Create: `scripts/kg/resolve_references.py`, `src/kg/chemtastes_references.tsv` (generated, committed)
- Test: `tests/test_kg_resolve_references.py`

**Interfaces:**
- Consumes: `data/raw/kg/ChemTastesDB_references.xlsx` (sheet `references`, columns `Reference code`, `Citation`, 145 rows).
- Produces: `src/kg/chemtastes_references.tsv` with columns `code citation doi matched_title year status` where `status ∈ {auto, unmatched, manual-ok, manual-reject}`; `ref_code(token: str) -> str` turning `Kinghorn2010_(15)/[276]` into `Kinghorn2010`; `match(citation, item) -> bool`; `resolve_all(rows, http, sleep) -> list[dict]`. Only `auto` and `manual-ok` rows are used by Task 5.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_kg_resolve_references.py
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
import resolve_references as rr  # noqa: E402

ACTON = "Acton, E. M., & Stone, H. (1976). Potential new artificial Sweetener from study of structure-taste relationships. Science, 193(4253), 584-586."
HIT = {"DOI": "10.1126/science.959816", "title": ["Potential New Artificial Sweetener from Study of Structure-Taste Relationships"],
       "issued": {"date-parts": [[1976, 8, 13]]}}

def test_ref_code_strips_record_locators():
    assert rr.ref_code("Kinghorn2010_(15)/[276]") == "Kinghorn2010"
    assert rr.ref_code("Belitz2009_[948]") == "Belitz2009"
    assert rr.ref_code("Dagan-Wiener2017") == "Dagan-Wiener2017"
    assert rr.ref_code("Arnoldi1995_((-)-1)") == "Arnoldi1995"

def test_match_requires_title_inside_citation_and_same_year():
    assert rr.match(ACTON, HIT)
    assert not rr.match(ACTON, {**HIT, "issued": {"date-parts": [[1977]]}})
    assert not rr.match(ACTON, {**HIT, "title": ["Something else entirely"]})

def test_resolve_all_marks_auto_and_unmatched():
    def http(url, data=None, headers=None):
        body = {"message": {"items": [HIT]}} if "Acton" in url else {"message": {"items": []}}
        return 200, json.dumps(body)
    out = rr.resolve_all([{"code": "Acton1976", "citation": ACTON},
                          {"code": "Belitz2009", "citation": "Belitz, H.-D. (2009). Food chemistry. Springer."}],
                         http=http, sleep=0)
    assert out[0]["doi"] == "10.1126/science.959816" and out[0]["status"] == "auto"
    assert out[1]["doi"] == "" and out[1]["status"] == "unmatched"

def test_shipped_reference_table_covers_every_code_in_the_database():
    import resolve_compounds as rc
    codes = {rr.ref_code(t.strip()) for r in rc.read_chemtastes(ROOT / "data/raw/kg/ChemTastesDB_database.xlsx")
             for t in r["refs"].split(";") if t.strip()}
    table = {r["code"] for r in rr.load_table(ROOT / "src/kg/chemtastes_references.tsv")}
    assert codes <= table, sorted(codes - table)[:20]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_kg_resolve_references.py -q`
Expected: `ModuleNotFoundError: No module named 'resolve_references'`.

- [ ] **Step 3: Write `scripts/kg/resolve_references.py`**

```python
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

CROSSREF = "https://api.crossref.org/works?rows=1&mailto=chang.sun@maastrichtuniversity.nl&query.bibliographic="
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
    req = urllib.request.Request(url, headers={"User-Agent": "HTO-kg/0.1 (mailto:chang.sun@maastrichtuniversity.nl)"})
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
```

- [ ] **Step 4: Run the unit tests (the shipped-table test still fails)**

Run: `$PYTHON -m pytest tests/test_kg_resolve_references.py -q`
Expected: 3 passed, 1 failed (`chemtastes_references.tsv` absent).

- [ ] **Step 5: Resolve (network, ~3 min)**

Run: `$PYTHON scripts/kg/resolve_references.py`
Expected: `wrote src/kg/chemtastes_references.tsv: 145 references, N matched automatically`. Record N in the ledger. Open the TSV and spot-check five `auto` rows: title and year must agree with the citation. If the completeness test reports database codes missing from the references sheet, add them as rows with `status=unmatched` and the citation text `code only; not in ChemTastesDB_references.xlsx` and ledger them.

- [ ] **Step 6: Run the tests and commit**

Run: `$PYTHON -m pytest tests/test_kg_resolve_references.py -q`
Expected: 4 passed.
```bash
git add scripts/kg/resolve_references.py src/kg/chemtastes_references.tsv tests/test_kg_resolve_references.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "kg: resolve ChemTastesDB reference codes to DOIs through Crossref (strict title+year match)

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 5: ChemTastesDB → tastant claims

**Files:**
- Create: `scripts/kg/chemtastes2rdf.py`, `kg/tastant-chemtastes.ttl` (generated, committed), `docs/kg/chemtastes-gaps.md` (generated, committed)
- Modify: `Makefile` (new `kg` target)
- Test: `tests/test_kg_chemtastes.py`

**Interfaces:**
- Consumes: `read_chemtastes` (Task 3), `load_ids`/`compound_node`/`AGENTS`/`describe_agents`/`new_activity`/`bind_kg` (Task 2), `classify`/`load_map` (Task 2), `ref_code`/`load_table` (Task 4), `add_provenance`, `load_curator` (hto_common).
- Produces: `convert(xlsx, ids_path, refs_path, map_path, out, gap_report) -> dict` (counts), CLI `chemtastes2rdf.py [--xlsx] [--ids] [--refs] [--map] [--out] [--gap-report]`; claim IRIs `ex:claim/chemtastes/<4-digit id>/<quality local>/<present|absent>`; compound nodes per D-K4 with `rdfs:label`, `HTO:0000608` SMILES, `oboInOwl:hasDbXref "PubChem:CID"`, `"CAS:…"`, `dcterms:identifier "ChemTastesDB:<id>"`; `rdf:type CHEBI:24431` only on PubChem and local nodes.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_kg_chemtastes.py
import pathlib, subprocess, sys, openpyxl, rdflib
from rdflib.namespace import RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = "http://purl.obolibrary.org/obo/HTO_"; OBO = "http://purl.obolibrary.org/obo/"
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#"); DCT = rdflib.Namespace("http://purl.org/dc/terms/")
def T(l): return rdflib.URIRef(HTO + l)

HEADER = ("ID", "Name", "PubChem CID", "CAS number", "canonical SMILES", "Taste", "Class taste", "Reference_(cod)/[pp]")
ROWS = [("0001", "(-)-Haematoxylin", 320930, "517-28-2", "Oc1cc2c(cc1O)C1c3ccc(c(c3OCC1(O)C2)O)O", "Sweet", "Sweetness", "Arnoldi1995_((-)-1); Acton1976"),
        ("3214", "(-)-Hesperitin", 72281, "520-33-2", "COc1ccc(cc1O)C1CC(=O)c2c(cc(cc2O1)O)O", "Bitter; Sweet", "Multitaste", "Dagan-Wiener2019_(894)"),
        ("3218", "1-Cycloheptene-1-carboxaldehyde oxime", "*", "*", "ON=CC1=CCCCCC1", "Sweet/Bitter", "Multitaste", "Shallenberger1993_[264]"),
        ("0005", "Dup A", 999, "1-1-1", "C", "Sweet; Non-sweet(3)", "Sweetness", "Acton1976"),
        ("0006", "Dup B", 999, "1-1-2", "CC", "Tasteless", "Tastelessness", "Acton1976")]
IDS = ("key\tname\tcid\tcid_status\tchebi\tchembl\tgtopdb\tinchikey\n"
       "chemtastes:0001\t(-)-Haematoxylin\t320930\tdb\t\t\t\t\n"
       "chemtastes:3214\t(-)-Hesperitin\t72281\tdb\tCHEBI:28230\tCHEMBL399121\t\tAIONOLUJZLIMTK-AWEZNQCLSA-N\n"
       "chemtastes:3218\tx\t\tnone\t\t\t\t\n"
       "chemtastes:0005\tDup A\t999\tdb\t\t\t\t\nchemtastes:0006\tDup B\t999\tdb\t\t\t\t\n")
REFS = ("code\tcitation\tdoi\tmatched_title\tyear\tstatus\n"
        "Acton1976\tActon (1976) Science\t10.1126/science.959816\tt\t1976\tauto\n"
        "Arnoldi1995\tArnoldi (1995)\t\t\t\tunmatched\nDagan-Wiener2019\tx\t\t\t\tunmatched\nShallenberger1993\tx\t\t\t\tunmatched\n")

def build(tmp_path, rows=ROWS):
    xlsx = tmp_path / "db.xlsx"; wb = openpyxl.Workbook(); ws = wb.active; ws.title = "ChemTastesDB"
    ws.append(HEADER); [ws.append(r) for r in rows]; wb.save(xlsx)
    (tmp_path / "ids.tsv").write_text(IDS); (tmp_path / "refs.tsv").write_text(REFS)
    out = tmp_path / "kg.ttl"
    r = subprocess.run([sys.executable, "scripts/kg/chemtastes2rdf.py", "--xlsx", str(xlsx), "--ids", str(tmp_path / "ids.tsv"),
                        "--refs", str(tmp_path / "refs.tsv"), "--out", str(out), "--gap-report", str(tmp_path / "gaps.md")],
                       cwd=ROOT, capture_output=True, text=True)
    g = rdflib.Graph()
    if out.exists(): g.parse(out, format="turtle")
    return r, g

def test_one_claim_per_compound_quality_with_absence_class(tmp_path):
    r, g = build(tmp_path); assert r.returncode == 0, r.stderr
    present = set(g.subjects(RDF.type, T("0000430"))); absent = set(g.subjects(RDF.type, T("0000432")))
    assert len(present) == 6 and len(absent) == 2          # sweet; bitter+sweet; sweet+bitter; sweet | non-sweet, tasteless
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/chemtastes/0006/0000110/absent")
    assert (c, T("0000602"), T("0000110")) in g

def test_compound_nodes_follow_the_policy(tmp_path):
    _, g = build(tmp_path)
    chebi = rdflib.URIRef(OBO + "CHEBI_28230"); pubchem = rdflib.URIRef("https://identifiers.org/pubchem.compound:320930")
    local = rdflib.URIRef("https://w3id.org/hto/data/compound/chemtastes/3218")
    for node in (chebi, pubchem, local):
        assert (None, T("0000601"), node) in g, node
        assert (node, RDFS.label, None) in g and (node, T("0000608"), None) in g
    assert (chebi, RDF.type, rdflib.URIRef(OBO + "CHEBI_24431")) not in g
    assert (local, RDF.type, rdflib.URIRef(OBO + "CHEBI_24431")) in g
    assert (pubchem, rdflib.URIRef("http://www.geneontology.org/formats/oboInOwl#hasDbXref"), rdflib.Literal("CAS:517-28-2")) in g

def test_claims_carry_database_record_evidence_and_sources(tmp_path):
    _, g = build(tmp_path)
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/chemtastes/0001/0000111/present")
    assert (c, T("0000094"), T("0000245")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://doi.org/10.5281/zenodo.15051366")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://doi.org/10.1126/science.959816")) in g
    assert (c, PROV.wasAttributedTo, rdflib.URIRef("https://w3id.org/hto/data/agent/chemtastesdb")) in g
    assert (c, PROV.wasGeneratedBy, None) in g
    stmt = str(next(g.objects(c, T("0000093"))))
    assert "0001" in stmt and "Sweet" in stmt and "Arnoldi1995" in stmt
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:")) not in g

def test_shared_cid_keeps_both_records_claims(tmp_path):
    """Review focus 4."""
    _, g = build(tmp_path)
    node = rdflib.URIRef("https://identifiers.org/pubchem.compound:999")
    claims = set(g.subjects(T("0000601"), node))
    assert {str(c).split("/")[-3] for c in claims} == {"0005", "0006"}
    assert len(claims) == 3

def test_converter_exits_nonzero_on_unmapped_descriptor(tmp_path):
    """Review focus 2."""
    rows = ROWS + [("0009", "Weird", 1, "1", "C", "Chalky", "Miscellaneous", "Acton1976")]
    r, _ = build(tmp_path, rows)
    assert r.returncode == 1 and "chalky" in r.stderr and "0009" in r.stderr

def test_gap_report_lists_skipped_tokens_and_resolution(tmp_path):
    rows = ROWS + [("0010", "Odd", 2, "2", "CC", "Sulphurous; Bitter", "Bitterness", "Acton1976")]
    r, _ = build(tmp_path, rows); assert r.returncode == 0, r.stderr
    text = (tmp_path / "gaps.md").read_text()
    assert "sulphurous" in text and "none" in text and "db" in text

def test_shipped_graph_is_large_and_well_formed():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "tastant-chemtastes.ttl", format="turtle")
    assert len(set(g.subjects(RDF.type, T("0000430")))) > 3500
    assert len(set(g.objects(None, T("0000601")))) > 3500
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_kg_chemtastes.py -q`
Expected: 7 failed (script absent → returncode 2 / file absent).

- [ ] **Step 3: Write `scripts/kg/chemtastes2rdf.py`**

```python
#!/usr/bin/env python3
"""ChemTastesDB -> kg/tastant-chemtastes.ttl (CC BY 4.0).

One HTO:0000430 tastant taste claim per (compound, present quality) and one
HTO:0000432 tastant taste absence claim per (compound, absent quality), both
read from the `Taste` descriptor (D-K1). Evidence type is HTO:0000245 database
record (D-K3); every claim derives from the Zenodo DOI and from each reference
DOI Crossref matched (Task 4). Compound nodes follow D-K4. Offline: reads the
committed caches only."""
from __future__ import annotations
import argparse, collections, pathlib, sys
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import (AGENTS, CHEMTASTES_DOI, DATABASE_RECORD, EX, KG, OBO, OBOINOWL, PROV, RAW, ROOT, SRC,  # noqa: E402
                       bind_kg, compound_node, describe_agents, hto, load_ids, new_activity)
from hto_common import add_provenance, load_curator  # noqa: E402
from descriptors import UnmappedDescriptor, classify, load_map  # noqa: E402
from resolve_compounds import read_chemtastes  # noqa: E402
from resolve_references import load_table, ref_code  # noqa: E402

CHEMICAL_ENTITY = OBO["CHEBI_24431"]
CLAIM_CLASS = {"present": "0000430", "absent": "0000432"}


def convert(xlsx: pathlib.Path, ids_path: pathlib.Path, refs_path: pathlib.Path, map_path: pathlib.Path,
            out: pathlib.Path, gap_report: pathlib.Path) -> dict:
    ids, mapping, curator = load_ids(ids_path), load_map(map_path), load_curator()
    dois = {r["code"]: r["doi"] for r in load_table(refs_path) if r["status"] in ("auto", "manual-ok") and r["doi"]}
    g = Graph(); bind_kg(g); describe_agents(g, ("chemtastesdb",))
    activity = new_activity(g, "chemtastes2rdf", curator, [CHEMTASTES_DOI])
    counts = collections.Counter(); skipped = collections.Counter(); status = collections.Counter()
    errors = []
    for row in read_chemtastes(xlsx):
        key = row["key"]; local_id = key.split(":")[1]
        try:
            pairs = classify(row["taste"], mapping)
        except UnmappedDescriptor as e:
            errors.append(f"{row['id']} ({row['name']}): unmapped descriptor {e!s} in {row['taste']!r}"); continue
        for tok in [t for t in __import__("descriptors").tokenise(row["taste"]) if mapping.get(t, ("",))[0] == "skip"]:
            skipped[tok] += 1
        idrow = ids.get(key)
        if idrow is None:
            errors.append(f"{row['id']}: not in {ids_path.name}; run scripts/kg/resolve_compounds.py"); continue
        status[idrow.get("cid_status") or "none"] += 1
        node = compound_node(key, ids)
        g.add((node, RDFS.label, Literal(row["name"])))
        if row["smiles"]:
            g.add((node, hto("0000608"), Literal(row["smiles"])))
        g.add((node, DCTERMS.identifier, Literal(f"ChemTastesDB:{local_id}")))
        if row["cid"]:
            g.add((node, OBOINOWL.hasDbXref, Literal(f"PubChem:{row['cid']}")))
        if row["cas"]:
            g.add((node, OBOINOWL.hasDbXref, Literal(f"CAS:{row['cas']}")))
        if not str(node).startswith(str(OBO)):
            g.add((node, RDF.type, CHEMICAL_ENTITY))
        codes = [ref_code(t) for t in row["refs"].split(";") if t.strip()]
        statement = f"ChemTastesDB v2.1 record {local_id} ({row['name']}): Taste = {row['taste']}; Class = {row['cls']}; refs = {row['refs']}"
        for quality, polarity in sorted(pairs):
            claim = EX[f"claim/chemtastes/{local_id}/{quality}/{polarity}"]
            g.add((claim, RDF.type, hto(CLAIM_CLASS[polarity])))
            g.add((claim, hto("0000601"), node)); g.add((claim, hto("0000602"), hto(quality)))
            add_provenance(g, claim, statement, DATABASE_RECORD, None)      # writes 0000093 / 0000094 only
            g.add((claim, PROV.wasDerivedFrom, CHEMTASTES_DOI)); g.add((claim, DCTERMS.source, CHEMTASTES_DOI))
            for code in codes:
                if code in dois:
                    doi = URIRef(f"https://doi.org/{dois[code]}")
                    g.add((claim, PROV.wasDerivedFrom, doi)); g.add((claim, DCTERMS.source, doi))
            g.add((claim, PROV.wasAttributedTo, AGENTS["chemtastesdb"])); g.add((claim, PROV.wasGeneratedBy, activity))
            counts[polarity] += 1
    if errors:
        print("error:\n  " + "\n  ".join(errors), file=sys.stderr); return {"errors": len(errors)}
    out.parent.mkdir(parents=True, exist_ok=True); g.serialize(destination=out, format="turtle")
    lines = ["# ChemTastesDB conversion: gaps and resolution", "", "Generated by `scripts/kg/chemtastes2rdf.py`.", "",
             "| Claims | Count |", "|---|---|", f"| present | {counts['present']} |", f"| absent | {counts['absent']} |", "",
             "| Compound resolution (cid_status) | Records |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(status.items())]
    lines += ["", "| Descriptor token skipped (not a taste quality) | Occurrences |", "|---|---|"] + \
             [f"| {k} | {v} |" for k, v in skipped.most_common()]
    gap_report.parent.mkdir(parents=True, exist_ok=True); gap_report.write_text("\n".join(lines) + "\n")
    return {"triples": len(g), **counts, "status": dict(status)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--xlsx", type=pathlib.Path, default=RAW / "ChemTastesDB_database.xlsx")
    ap.add_argument("--ids", type=pathlib.Path, default=SRC / "compound_ids.tsv")
    ap.add_argument("--refs", type=pathlib.Path, default=SRC / "chemtastes_references.tsv")
    ap.add_argument("--map", type=pathlib.Path, default=SRC / "chemtastes_descriptors.tsv")
    ap.add_argument("--out", type=pathlib.Path, default=KG / "tastant-chemtastes.ttl")
    ap.add_argument("--gap-report", type=pathlib.Path, default=ROOT / "docs" / "kg" / "chemtastes-gaps.md")
    a = ap.parse_args()
    r = convert(a.xlsx, a.ids, a.refs, a.map, a.out, a.gap_report)
    if r.get("errors"):
        return 1
    print(f"wrote {a.out}: {r['triples']} triples, {r.get('present', 0)} present and {r.get('absent', 0)} absence claims")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```
(Replace the `__import__("descriptors").tokenise` call with a plain `from descriptors import tokenise` import at the top; it is written inline above only to keep the import list visible.)

- [ ] **Step 4: Run the unit tests**

Run: `$PYTHON -m pytest tests/test_kg_chemtastes.py -q -k "not shipped"`
Expected: 6 passed. The `present` count in the first test assumes `Sweet; Non-sweet(3)` yields sweet-present + sweet-absent and `Tasteless` yields one absence: 1 + 2 + 2 + 1 = 6 present, 2 absent.

- [ ] **Step 5: Build the shipped graph and the Makefile target**

Add to `Makefile` (and `kg` to `.PHONY`):
```make
# Knowledge graphs. Converters are offline; the caches they read were written
# by the resolve_* scripts (network) and are committed.
kg: build
	$(PYTHON) scripts/kg/chemtastes2rdf.py
```
Run: `make kg`
Expected: `wrote kg/tastant-chemtastes.ttl: N triples, P present and A absence claims` with P > 3500. Record N, P, A in the ledger.

- [ ] **Step 6: Run the full test file and commit**

Run: `$PYTHON -m pytest tests/test_kg_chemtastes.py -q`
Expected: 7 passed.
```bash
git add scripts/kg/chemtastes2rdf.py kg/tastant-chemtastes.ttl docs/kg/chemtastes-gaps.md Makefile tests/test_kg_chemtastes.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "kg: ChemTastesDB -> tastant taste claims and absence claims with database-record evidence (CC BY 4.0 file)

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 6: Guide to PHARMACOLOGY → receptor ligand claims

**Files:**
- Create: `scripts/kg/gtopdb_extract.py`, `data/raw/kg/gtopdb_taste_interactions.csv`, `data/raw/kg/gtopdb_taste_ligands.csv` (generated, committed), `src/kg/receptor_actions.tsv`, `scripts/kg/receptors2rdf.py`, `kg/tastant-receptors.ttl` (generated, committed)
- Modify: `src/kg/compound_ids.tsv` (+ gtopdb keys), `Makefile` (`kg` target)
- Test: `tests/test_kg_receptors.py`

**Interfaces:**
- Consumes: `tmp/kg/gtopdb_interactions.csv`, `tmp/kg/gtopdb_ligands.csv` (Task 0, full downloads; first line is `"# GtoPdb Version: X - published: DATE"`, second line the header); `hgnc_by_symbol`, `compound_node`, `AGENTS`, `new_activity` (Task 2); `resolve_compounds.py --gtopdb-ligands` (Task 3).
- Produces: `gtopdb_extract.py --interactions --ligands --out-dir` writing the two filtered CSVs (version line preserved as line 1); `src/kg/receptor_actions.tsv` columns `action class note` mapping GtoPdb `Type` words to `HTO:0000434` / `HTO:0000435` / `HTO:0000433`; `receptors2rdf.py [--gtopdb CSV] [--gtopdb-ligands CSV] [--chembl JSON] [--chembl-targets TSV] [--ids TSV] [--actions TSV] [--out TTL]` with `convert_gtopdb(rows, ligands, ids, actions, genes, g, curator) -> int`; claim IRIs `ex:claim/gtopdb/<ligand id>/<target id>/<n>` (n = 1-based index within the pair); GtoPdb ligand page IRI `https://www.guidetopharmacology.org/GRAC/LigandDisplayForward?ligandId=<id>`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_kg_receptors.py
import csv, pathlib, subprocess, sys, rdflib
from rdflib.namespace import RDF, RDFS
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
HTO = "http://purl.obolibrary.org/obo/HTO_"
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
def T(l): return rdflib.URIRef(HTO + l)
HGNC = "https://identifiers.org/hgnc/"

INTERACTION_COLS = ["Target", "Target ID", "Target Gene Symbol", "Target UniProt ID", "Target Species", "Ligand ID", "Ligand",
                    "Ligand Type", "Type", "Action", "Affinity Units", "Affinity High", "Affinity Median", "Affinity Low",
                    "Assay Description", "PubMed ID"]
def interactions_csv(tmp_path, rows):
    p = tmp_path / "interactions.csv"
    with open(p, "w", newline="") as fh:
        fh.write('"# GtoPdb Version: 2026.3.1 - published: 2026-10-12"\n')
        w = csv.DictWriter(fh, fieldnames=INTERACTION_COLS); w.writeheader(); [w.writerow(r) for r in rows]
    return p
def ligands_csv(tmp_path, rows):
    p = tmp_path / "ligands.csv"
    with open(p, "w", newline="") as fh:
        fh.write('"# GtoPdb Version: 2026.3.1 - published: 2026-10-12"\n')
        w = csv.DictWriter(fh, fieldnames=["Ligand ID", "Name", "PubChem CID", "SMILES", "InChIKey"]); w.writeheader(); [w.writerow(r) for r in rows]
    return p
def row(**kw):
    base = {c: "" for c in INTERACTION_COLS}
    base.update({"Target": "<i>TAS2R38</i>", "Target ID": "682", "Target Gene Symbol": "TAS2R38", "Target Species": "Human",
                 "Ligand ID": "12496", "Ligand": "phenylthiocarbamide", "Type": "Agonist", "Action": "Agonist",
                 "Affinity Units": "pEC50", "Affinity Median": "5.68", "PubMed ID": "15723792"})
    base.update(kw); return base

def test_extract_keeps_only_human_rows_on_hto_genes(tmp_path):
    import gtopdb_extract as ge
    src = interactions_csv(tmp_path, [row(), row(**{"Target Gene Symbol": "ALOX12", "Target ID": "1387"}),
                                      row(**{"Target Species": "Rat"})])
    lig = ligands_csv(tmp_path, [{"Ligand ID": "12496", "Name": "phenylthiocarbamide", "PubChem CID": "676454", "SMILES": "NC(=S)Nc1ccccc1", "InChIKey": "x"},
                                 {"Ligand ID": "1", "Name": "other", "PubChem CID": "2", "SMILES": "C", "InChIKey": "y"}])
    out = tmp_path / "out"; n = ge.extract(src, lig, out)
    kept = (out / "gtopdb_taste_interactions.csv").read_text().splitlines()
    assert kept[0].startswith('"# GtoPdb Version') and len(kept) == 3 and n == 1
    assert len((out / "gtopdb_taste_ligands.csv").read_text().splitlines()) == 3

def convert(tmp_path, rows, ids_text=None):
    inter = interactions_csv(tmp_path, rows)
    lig = ligands_csv(tmp_path, [{"Ligand ID": "12496", "Name": "phenylthiocarbamide", "PubChem CID": "676454", "SMILES": "x", "InChIKey": "y"},
                                 {"Ligand ID": "6792", "Name": "acetazolamide", "PubChem CID": "1986", "SMILES": "x", "InChIKey": "z"}])
    ids = tmp_path / "ids.tsv"
    ids.write_text(ids_text or "key\tname\tcid\tcid_status\tchebi\tchembl\tgtopdb\tinchikey\n"
                   "gtopdb:12496\tphenylthiocarbamide\t676454\tdb\tCHEBI:46261\t\t12496\ty\n")
    out = tmp_path / "r.ttl"
    r = subprocess.run([sys.executable, "scripts/kg/receptors2rdf.py", "--gtopdb", str(inter), "--gtopdb-ligands", str(lig),
                        "--ids", str(ids), "--out", str(out)], cwd=ROOT, capture_output=True, text=True)
    g = rdflib.Graph()
    if out.exists(): g.parse(out, format="turtle")
    return r, g

def test_agonist_row_becomes_an_activation_claim_with_potency(tmp_path):
    r, g = convert(tmp_path, [row()]); assert r.returncode == 0, r.stderr
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/12496/682/1")
    assert (c, RDF.type, T("0000434")) in g
    assert (c, T("0000601"), rdflib.URIRef("http://purl.obolibrary.org/obo/CHEBI_46261")) in g
    assert (c, T("0000609"), rdflib.URIRef(HGNC + "9584")) in g
    assert (c, T("0000610"), rdflib.Literal("agonist")) in g
    assert (c, T("0000611"), rdflib.Literal("5.68", datatype=rdflib.XSD.decimal)) in g
    assert (c, T("0000612"), rdflib.Literal("pEC50")) in g
    assert (c, T("0000094"), T("0000245")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:15723792")) in g
    assert (c, PROV.wasAttributedTo, rdflib.URIRef("https://w3id.org/hto/data/agent/gtopdb")) in g
    assert "2026.3.1" in str(next(g.objects(c, T("0000093"))))

def test_multi_pmid_row_derives_from_each(tmp_path):
    """Review focus 3."""
    _, g = convert(tmp_path, [row(**{"PubMed ID": "15603956|20605094"})])
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/12496/682/1")
    assert {str(o) for o in g.objects(c, PROV.wasDerivedFrom)} >= {"https://identifiers.org/pubmed:15603956", "https://identifiers.org/pubmed:20605094"}

def test_row_without_pmid_derives_from_gtopdb_page(tmp_path):
    _, g = convert(tmp_path, [row(**{"PubMed ID": ""})])
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/12496/682/1")
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://www.guidetopharmacology.org/GRAC/LigandDisplayForward?ligandId=12496")) in g

def test_inhibitor_without_median_uses_high_low_mean_and_two_rows_get_two_claims(tmp_path):
    rows = [row(**{"Target Gene Symbol": "CA4", "Target ID": "2599", "Ligand ID": "6792", "Ligand": "acetazolamide", "Type": "Inhibitor",
                   "Affinity Units": "pKi", "Affinity Median": "", "Affinity High": "7.6", "Affinity Low": "7.1"}),
            row(**{"Target Gene Symbol": "CA4", "Target ID": "2599", "Ligand ID": "6792", "Ligand": "acetazolamide", "Type": "Inhibitor",
                   "Affinity Units": "-", "Affinity Median": ""})]
    r, g = convert(tmp_path, rows); assert r.returncode == 0, r.stderr
    c1 = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/6792/2599/1"); c2 = rdflib.URIRef("https://w3id.org/hto/data/claim/gtopdb/6792/2599/2")
    assert (c1, RDF.type, T("0000435")) in g and (c2, RDF.type, T("0000435")) in g
    assert (c1, T("0000611"), rdflib.Literal("7.35", datatype=rdflib.XSD.decimal)) in g
    assert (c2, T("0000611"), None) not in g and (c2, T("0000612"), None) not in g
    # ligand not in the id cache: PubChem IRI from the ligands file is the fallback
    assert (c1, T("0000601"), rdflib.URIRef("https://identifiers.org/pubchem.compound:1986")) in g

def test_unknown_action_word_fails(tmp_path):
    r, _ = convert(tmp_path, [row(Type="Teleporter")])
    assert r.returncode == 1 and "Teleporter" in r.stderr

def test_shipped_receptor_graph_covers_tas2r38_agonists():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "tastant-receptors.ttl", format="turtle")
    tas2r38 = [c for c in g.subjects(T("0000609"), rdflib.URIRef(HGNC + "9584")) if (c, RDF.type, T("0000434")) in g]
    assert len(tas2r38) >= 5
    assert len(set(g.subjects(RDF.type, T("0000434")))) + len(set(g.subjects(RDF.type, T("0000435")))) >= 200
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_kg_receptors.py -q`
Expected: 8 failed (modules absent).

- [ ] **Step 3: Write `scripts/kg/gtopdb_extract.py`**

```python
#!/usr/bin/env python3
"""Filter the full Guide to PHARMACOLOGY downloads to the human rows on HTO's
receptor genes, so what is committed is 0.3 MB and reviewable. The version
comment line is kept as line 1 of each output; receptors2rdf reads it."""
from __future__ import annotations
import argparse, csv, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import RAW, ROOT, hgnc_by_symbol  # noqa: E402


def read_gtopdb(path: pathlib.Path) -> tuple[str, list[dict], list[str]]:
    with open(path, newline="") as fh:
        version = fh.readline().strip()
        reader = csv.DictReader(fh)
        return version, list(reader), reader.fieldnames


def write_gtopdb(path: pathlib.Path, version: str, fieldnames: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="") as fh:
        fh.write(version + "\n")
        w = csv.DictWriter(fh, fieldnames=fieldnames); w.writeheader(); w.writerows(rows)


def extract(interactions: pathlib.Path, ligands: pathlib.Path, out_dir: pathlib.Path) -> int:
    genes = hgnc_by_symbol()
    v, rows, cols = read_gtopdb(interactions)
    kept = [r for r in rows if r["Target Gene Symbol"] in genes and r["Target Species"] == "Human"]
    ids = {r["Ligand ID"] for r in kept}
    lv, lrows, lcols = read_gtopdb(ligands)
    lkept = [r for r in lrows if r["Ligand ID"] in ids]
    out_dir.mkdir(parents=True, exist_ok=True)
    write_gtopdb(out_dir / "gtopdb_taste_interactions.csv", v, cols, kept)
    write_gtopdb(out_dir / "gtopdb_taste_ligands.csv", lv, lcols, lkept)
    return len(kept)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--interactions", type=pathlib.Path, default=ROOT / "tmp" / "kg" / "gtopdb_interactions.csv")
    ap.add_argument("--ligands", type=pathlib.Path, default=ROOT / "tmp" / "kg" / "gtopdb_ligands.csv")
    ap.add_argument("--out-dir", type=pathlib.Path, default=RAW)
    a = ap.parse_args()
    n = extract(a.interactions, a.ligands, a.out_dir)
    print(f"kept {n} interactions on HTO genes -> {a.out_dir}", file=sys.stderr); return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Write `src/kg/receptor_actions.tsv`**

```
action	class	note
Agonist	HTO:0000434	
Activator	HTO:0000434	ion channels (TRPV1, TRPA1, TRPM8)
Antagonist	HTO:0000435	
Channel blocker	HTO:0000435	
Inhibitor	HTO:0000435	enzymes (CA4) and transporters
Gating inhibitor	HTO:0000435	
Allosteric modulator	HTO:0000433	direction not stated in the Type column; kept on the parent class
None	HTO:0000433	GtoPdb left the type empty
```

- [ ] **Step 5: Write `scripts/kg/receptors2rdf.py`** (GtoPdb part; Task 7 adds the ChEMBL part to the same file)

```python
#!/usr/bin/env python3
"""GtoPdb (+ ChEMBL, Task 7) -> kg/tastant-receptors.ttl (CC BY-SA 4.0).

One HTO:0000433/434/435 receptor ligand claim per source row: compound node per
D-K4 (fallback: PubChem IRI from the ligands file), `claim receptor` = the HGNC
gene IRI plan 1 imported, `ligand action` = the source's own word, potency as
value + type when the source gives one. Evidence type is database record (D-K3);
derivation is each PMID the source lists, else the source's own record page."""
from __future__ import annotations
import argparse, collections, csv, json, pathlib, sys
from decimal import Decimal
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import (AGENTS, CHEMBL_CPD, DATABASE_RECORD, EX, KG, OBO, OBOINOWL, PROV, RAW, SRC,  # noqa: E402
                       bind_kg, compound_node, describe_agents, hgnc_by_symbol, hto, load_ids, new_activity)
from hto_common import IDENTIFIERS, add_provenance, load_curator  # noqa: E402
from gtopdb_extract import read_gtopdb  # noqa: E402

CHEMICAL_ENTITY = OBO["CHEBI_24431"]
LIGAND_PAGE = "https://www.guidetopharmacology.org/GRAC/LigandDisplayForward?ligandId="
TARGET_PAGE = "https://www.guidetopharmacology.org/GRAC/ObjectDisplayForward?objectId="


class ConversionError(Exception):
    pass


def load_actions(path: pathlib.Path) -> dict[str, str]:
    with open(path) as fh:
        return {r["action"]: r["class"].split(":")[1] for r in csv.DictReader(fh, delimiter="\t")}


def pmids(cell: str) -> list[str]:
    return [p.strip() for p in (cell or "").split("|") if p.strip().isdigit()]


def potency(row: dict) -> tuple[Decimal | None, str]:
    units = (row.get("Affinity Units") or "").strip()
    if not units or units == "-":
        return None, ""
    med = (row.get("Affinity Median") or "").strip()
    if med:
        return Decimal(med).quantize(Decimal("0.01")), units
    hi, lo = (row.get("Affinity High") or "").strip(), (row.get("Affinity Low") or "").strip()
    if hi and lo:
        return ((Decimal(hi) + Decimal(lo)) / 2).quantize(Decimal("0.01")), units
    return None, ""


def describe_compound(g: Graph, node: URIRef, label: str, xrefs: list[str]) -> None:
    g.add((node, RDFS.label, Literal(label)))
    for x in xrefs:
        g.add((node, OBOINOWL.hasDbXref, Literal(x)))
    if not str(node).startswith(str(OBO)):
        g.add((node, RDF.type, CHEMICAL_ENTITY))


def convert_gtopdb(interactions: pathlib.Path, ligands: pathlib.Path, ids: dict, actions: dict[str, str],
                   genes: dict[str, URIRef], g: Graph, curator) -> int:
    version, rows, _ = read_gtopdb(interactions)
    _, lrows, _ = read_gtopdb(ligands)
    lig = {r["Ligand ID"]: r for r in lrows}
    activity = new_activity(g, "receptors2rdf/gtopdb", curator, [URIRef("https://www.guidetopharmacology.org/download.jsp")])
    ver = version.lstrip('"# ').split(" - ")[0].replace("GtoPdb Version: ", "")
    seen: collections.Counter = collections.Counter(); errors = []; n = 0
    for r in rows:
        action = (r.get("Type") or "None").strip() or "None"
        if action not in actions:
            errors.append(f"ligand {r['Ligand ID']} at {r['Target Gene Symbol']}: unknown action {action!r}; add it to receptor_actions.tsv"); continue
        gene = genes.get(r["Target Gene Symbol"])
        if gene is None:
            errors.append(f"{r['Target Gene Symbol']} is not an HTO receptor gene"); continue
        key = f"gtopdb:{r['Ligand ID']}"; l = lig.get(r["Ligand ID"], {})
        node = compound_node(key, ids, fallback_cid=l.get("PubChem CID", ""))
        describe_compound(g, node, r["Ligand"], [f"GtoPdb:{r['Ligand ID']}"] + ([f"PubChem:{l['PubChem CID']}"] if l.get("PubChem CID") else []))
        pair = (r["Ligand ID"], r["Target ID"]); seen[pair] += 1
        claim = EX[f"claim/gtopdb/{pair[0]}/{pair[1]}/{seen[pair]}"]
        g.add((claim, RDF.type, hto(actions[action])))
        g.add((claim, hto("0000601"), node)); g.add((claim, hto("0000609"), gene))
        g.add((claim, hto("0000610"), Literal(action.lower())))
        val, kind = potency(r)
        if val is not None:
            g.add((claim, hto("0000611"), Literal(str(val), datatype=XSD.decimal))); g.add((claim, hto("0000612"), Literal(kind)))
        stmt = f"GtoPdb {ver}: {r['Ligand']} — {action} at {r['Target Gene Symbol']} (human). {r.get('Assay Description') or ''}".strip()
        add_provenance(g, claim, stmt, DATABASE_RECORD, None)
        sources = [URIRef(f"{IDENTIFIERS}pubmed:{p}") for p in pmids(r.get("PubMed ID"))] or [URIRef(LIGAND_PAGE + r["Ligand ID"])]
        for s in sources:
            g.add((claim, PROV.wasDerivedFrom, s)); g.add((claim, DCTERMS.source, s))
        g.add((claim, DCTERMS.source, URIRef(TARGET_PAGE + r["Target ID"])))
        g.add((claim, PROV.wasAttributedTo, AGENTS["gtopdb"])); g.add((claim, PROV.wasGeneratedBy, activity)); n += 1
    if errors:
        raise ConversionError("\n  ".join(errors))
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gtopdb", type=pathlib.Path, default=RAW / "gtopdb_taste_interactions.csv")
    ap.add_argument("--gtopdb-ligands", type=pathlib.Path, default=RAW / "gtopdb_taste_ligands.csv")
    ap.add_argument("--chembl", type=pathlib.Path, default=None, help="chembl_activities.json (Task 7)")
    ap.add_argument("--chembl-targets", type=pathlib.Path, default=SRC / "chembl_targets.tsv")
    ap.add_argument("--ids", type=pathlib.Path, default=SRC / "compound_ids.tsv")
    ap.add_argument("--actions", type=pathlib.Path, default=SRC / "receptor_actions.tsv")
    ap.add_argument("--out", type=pathlib.Path, default=KG / "tastant-receptors.ttl")
    a = ap.parse_args()
    ids, actions, genes, curator = load_ids(a.ids), load_actions(a.actions), hgnc_by_symbol(), load_curator()
    g = Graph(); bind_kg(g); describe_agents(g, ("gtopdb", "chembl") if a.chembl else ("gtopdb",))
    try:
        n = convert_gtopdb(a.gtopdb, a.gtopdb_ligands, ids, actions, genes, g, curator)
        m = 0
        if a.chembl:
            from chembl_claims import convert_chembl   # Task 7
            m = convert_chembl(a.chembl, a.chembl_targets, ids, genes, g, curator)
    except ConversionError as e:
        print(f"error:\n  {e}", file=sys.stderr); return 1
    a.out.parent.mkdir(parents=True, exist_ok=True); g.serialize(destination=a.out, format="turtle")
    print(f"wrote {a.out}: {len(g)} triples, {n} GtoPdb claims, {m} ChEMBL claims"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 6: Run the unit tests**

Run: `$PYTHON -m pytest tests/test_kg_receptors.py -q -k "not shipped"`
Expected: 7 passed.

- [ ] **Step 7: Extract, resolve ligands (network, ~2 min), build**

Run:
```bash
$PYTHON scripts/kg/gtopdb_extract.py
$PYTHON scripts/kg/resolve_compounds.py --gtopdb-ligands data/raw/kg/gtopdb_taste_ligands.csv
$PYTHON scripts/kg/receptors2rdf.py
```
Expected: `kept 296 interactions` (or the current count; ledger it), resolver adds 235 `gtopdb:` rows, `wrote kg/tastant-receptors.ttl: … 296 GtoPdb claims, 0 ChEMBL claims`.
Add `$(PYTHON) scripts/kg/receptors2rdf.py` to the Makefile `kg` target.

- [ ] **Step 8: Run all receptor tests and commit**

Run: `$PYTHON -m pytest tests/test_kg_receptors.py -q`
Expected: 8 passed.
```bash
git add scripts/kg/gtopdb_extract.py scripts/kg/receptors2rdf.py src/kg/receptor_actions.tsv src/kg/compound_ids.tsv data/raw/kg/gtopdb_taste_interactions.csv data/raw/kg/gtopdb_taste_ligands.csv kg/tastant-receptors.ttl Makefile tests/test_kg_receptors.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "kg: Guide to PHARMACOLOGY ligand–receptor rows as receptor activation/inhibition claims (CC BY-SA file)

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 7: ChEMBL potency rows → receptor ligand claims

**Files:**
- Create: `scripts/kg/chembl_fetch.py`, `scripts/kg/chembl_claims.py`, `src/kg/chembl_targets.tsv`, `data/raw/kg/chembl_activities.json` (generated, committed)
- Modify: `src/kg/compound_ids.tsv` (+ chembl keys), `Makefile`
- Test: `tests/test_kg_chembl.py`

**Interfaces:**
- Consumes: ChEMBL REST (`/chembl/api/data/activity.json?target_chembl_id=…&limit=1000&offset=…`, `/molecule/<id>.json`, `/document/<id>.json`, `/status.json`); `receptors2rdf.py --chembl` (Task 6) imports `convert_chembl` from `chembl_claims`.
- Produces: `src/kg/chembl_targets.tsv` columns `target_chembl_id symbol hgnc`; `chembl_activities.json` = `{"chembl_version", "fetched", "activities": [...], "molecules": {id: {"inchikey", "pref_name"}}, "documents": {id: {"pubmed_id", "doi", "title"}}}` with activities filtered to `standard_type ∈ {EC50, IC50}` and `pchembl_value` present; `convert_chembl(json_path, targets_path, ids, genes, g, curator) -> int`; claim IRI `ex:claim/chembl/<activity_id>`; compound key `chembl:<molecule id>`, fallback node `https://identifiers.org/chembl.compound:<id>`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_kg_chembl.py
import json, pathlib, sys, rdflib
from rdflib.namespace import RDF
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "kg"))
HTO = "http://purl.obolibrary.org/obo/HTO_"; PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
def T(l): return rdflib.URIRef(HTO + l)

def activities_json(tmp_path, acts):
    d = {"chembl_version": "ChEMBL_37", "fetched": "2026-11-03", "activities": acts,
         "molecules": {"CHEMBL4524588": {"inchikey": "IPCRBOOJBPETMF-UHFFFAOYSA-N", "pref_name": None}},
         "documents": {"CHEMBL4419120": {"pubmed_id": None, "doi": None, "title": "patent"},
                       "CHEMBL1148466": {"pubmed_id": 20605094, "doi": "10.1/x", "title": "paper"}}}
    p = tmp_path / "chembl.json"; p.write_text(json.dumps(d)); return p

def act(**kw):
    base = {"activity_id": 1, "molecule_chembl_id": "CHEMBL4524588", "target_chembl_id": "CHEMBL4523248", "standard_type": "EC50",
            "standard_relation": "=", "standard_value": "15000.0", "standard_units": "nM", "pchembl_value": "4.82",
            "document_chembl_id": "CHEMBL4419120", "assay_chembl_id": "CHEMBL4419136",
            "assay_description": "Activity at human TAS2R38 expressed in HEK-293T cells assessed as calcium response"}
    base.update(kw); return base

def run(tmp_path, acts, ids=None):
    from chembl_claims import convert_chembl
    from kg_common import hgnc_by_symbol, bind_kg
    g = rdflib.Graph(); bind_kg(g)
    n = convert_chembl(activities_json(tmp_path, acts), ROOT / "src/kg/chembl_targets.tsv", ids or {}, hgnc_by_symbol(), g, None)
    return n, g

def test_ec50_row_is_an_activation_claim_with_pchembl_potency(tmp_path):
    n, g = run(tmp_path, [act()])
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/chembl/1"); assert n == 1
    assert (c, RDF.type, T("0000434")) in g
    assert (c, T("0000609"), rdflib.URIRef("https://identifiers.org/hgnc/9584")) in g
    assert (c, T("0000611"), rdflib.Literal("4.82", datatype=rdflib.XSD.decimal)) in g
    assert (c, T("0000612"), rdflib.Literal("pEC50")) in g
    assert (c, T("0000601"), rdflib.URIRef("https://identifiers.org/chembl.compound:CHEMBL4524588")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://www.ebi.ac.uk/chembl/document_report_card/CHEMBL4419120")) in g
    assert (c, PROV.wasAttributedTo, rdflib.URIRef("https://w3id.org/hto/data/agent/chembl")) in g

def test_ic50_row_is_inhibition_and_pubmed_document_adds_pmid(tmp_path):
    _, g = run(tmp_path, [act(activity_id=2, standard_type="IC50", document_chembl_id="CHEMBL1148466")])
    c = rdflib.URIRef("https://w3id.org/hto/data/claim/chembl/2")
    assert (c, RDF.type, T("0000435")) in g and (c, T("0000612"), rdflib.Literal("pIC50")) in g
    assert (c, PROV.wasDerivedFrom, rdflib.URIRef("https://identifiers.org/pubmed:20605094")) in g

def test_bounded_relation_marks_potency_type(tmp_path):
    """Review focus 5."""
    _, g = run(tmp_path, [act(activity_id=3, standard_relation=">")])
    assert (rdflib.URIRef("https://w3id.org/hto/data/claim/chembl/3"), T("0000612"), rdflib.Literal("pEC50 (bound)")) in g

def test_resolved_molecule_uses_the_chebi_node(tmp_path):
    ids = {"chembl:CHEMBL4524588": {"key": "chembl:CHEMBL4524588", "cid": "2723593", "chebi": "CHEBI:188350"}}
    _, g = run(tmp_path, [act()], ids)
    assert (None, T("0000601"), rdflib.URIRef("http://purl.obolibrary.org/obo/CHEBI_188350")) in g

def test_unknown_target_fails(tmp_path):
    import pytest; from receptors2rdf import ConversionError
    with pytest.raises(ConversionError):
        run(tmp_path, [act(target_chembl_id="CHEMBL9999999")])

def test_targets_table_covers_27_human_taste_receptors():
    import csv
    rows = list(csv.DictReader(open(ROOT / "src/kg/chembl_targets.tsv"), delimiter="\t"))
    assert len(rows) == 27 and all(r["hgnc"].startswith("HGNC:") for r in rows)

def test_shipped_json_is_filtered_to_potency_rows():
    d = json.loads((ROOT / "data/raw/kg/chembl_activities.json").read_text())
    assert d["activities"] and all(a["standard_type"] in ("EC50", "IC50") and a["pchembl_value"] for a in d["activities"])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_kg_chembl.py -q`
Expected: 7 failed.

- [ ] **Step 3: Write `src/kg/chembl_targets.tsv`**

```
target_chembl_id	symbol	hgnc
CHEMBL1613741	TAS1R2	HGNC:14905
CHEMBL1613742	TAS1R3	HGNC:15661
CHEMBL2034804	TAS2R31	HGNC:19113
CHEMBL3309105	TAS2R14	HGNC:14920
CHEMBL3309106	TAS2R16	HGNC:14921
CHEMBL3309107	TAS2R4	HGNC:14911
CHEMBL3309108	TAS2R41	HGNC:18883
CHEMBL3309109	TAS2R60	HGNC:20639
CHEMBL3309110	TAS2R9	HGNC:14917
CHEMBL3559704	TAS2R10	HGNC:14918
CHEMBL3559705	TAS2R20	HGNC:19109
CHEMBL3559706	TAS2R50	HGNC:18882
CHEMBL3988599	TAS2R8	HGNC:14915
CHEMBL4523248	TAS2R38	HGNC:9584
CHEMBL4523249	TAS2R39	HGNC:18886
CHEMBL4523250	TAS2R40	HGNC:18885
CHEMBL4523251	TAS2R43	HGNC:18875
CHEMBL4523252	TAS2R45	HGNC:18876
CHEMBL4523253	TAS2R46	HGNC:18877
CHEMBL4523254	TAS2R30	HGNC:19112
CHEMBL4523255	TAS2R19	HGNC:19108
CHEMBL4523360	TAS2R42	HGNC:18888
CHEMBL4523471	TAS2R13	HGNC:14919
CHEMBL4523472	TAS2R7	HGNC:14913
CHEMBL4523473	TAS2R5	HGNC:14912
CHEMBL4523474	TAS2R3	HGNC:14910
CHEMBL4523475	TAS2R1	HGNC:14909
```
(These are the 27 human targets `target.json?pref_name__icontains=taste receptor&organism=Homo sapiens` returned on 2026-11-02; the HGNC ids are the ones in `src/templates/receptors.tsv`. Step 5 checks each symbol against `hgnc_by_symbol()`.)

- [ ] **Step 4: Write `scripts/kg/chembl_fetch.py`**

```python
#!/usr/bin/env python3
"""Fetch ChEMBL activities on the human taste receptors into
data/raw/kg/chembl_activities.json. Keeps EC50/IC50 rows with a pChEMBL value
(D-K6), then the molecules' InChIKeys and the documents' PubMed ids / DOIs."""
from __future__ import annotations
import argparse, csv, datetime, json, pathlib, sys, time, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import RAW, SRC  # noqa: E402

API = "https://www.ebi.ac.uk/chembl/api/data"
KEEP_TYPES = ("EC50", "IC50")
FIELDS = ("activity_id", "molecule_chembl_id", "target_chembl_id", "standard_type", "standard_relation", "standard_value",
          "standard_units", "pchembl_value", "document_chembl_id", "assay_chembl_id", "assay_description")


def get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "HTO-kg/0.1", "Accept": "application/json"})
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))


def activities_for(target: str) -> list[dict]:
    out, offset = [], 0
    while True:
        d = get(f"{API}/activity.json?target_chembl_id={target}&limit=1000&offset={offset}")
        out += d["activities"]; offset += 1000
        if offset >= d["page_meta"]["total_count"]:
            return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--targets", type=pathlib.Path, default=SRC / "chembl_targets.tsv")
    ap.add_argument("--out", type=pathlib.Path, default=RAW / "chembl_activities.json")
    a = ap.parse_args()
    targets = [r["target_chembl_id"] for r in csv.DictReader(open(a.targets), delimiter="\t")]
    acts = []
    for t in targets:
        rows = [x for x in activities_for(t) if x["standard_type"] in KEEP_TYPES and x.get("pchembl_value")]
        acts += [{k: x.get(k) for k in FIELDS} for x in rows]
        print(f"  {t}: {len(rows)} potency rows", file=sys.stderr); time.sleep(0.3)
    molecules, documents = {}, {}
    for mid in sorted({x["molecule_chembl_id"] for x in acts}):
        m = get(f"{API}/molecule/{mid}.json"); s = m.get("molecule_structures") or {}
        molecules[mid] = {"inchikey": s.get("standard_inchi_key"), "pref_name": m.get("pref_name")}; time.sleep(0.2)
    for did in sorted({x["document_chembl_id"] for x in acts}):
        d = get(f"{API}/document/{did}.json")
        documents[did] = {"pubmed_id": d.get("pubmed_id"), "doi": d.get("doi"), "title": d.get("title")}; time.sleep(0.2)
    status = get(f"{API}/status.json")
    a.out.write_text(json.dumps({"chembl_version": status["chembl_db_version"], "fetched": datetime.date.today().isoformat(),
                                 "activities": acts, "molecules": molecules, "documents": documents}, indent=1))
    print(f"wrote {a.out}: {len(acts)} activities, {len(molecules)} molecules, {len(documents)} documents", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 5: Write `scripts/kg/chembl_claims.py`**

```python
#!/usr/bin/env python3
"""ChEMBL potency rows -> receptor ligand claims, appended to the GtoPdb graph by
receptors2rdf.py. EC50 = activation, IC50 = inhibition; pChEMBL is the potency;
an inequality relation marks the type as a bound (review focus 5)."""
from __future__ import annotations
import csv, json, pathlib, sys
from rdflib import Graph, Literal, RDF, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import AGENTS, CHEMBL_CPD, DATABASE_RECORD, EX, PROV, compound_node, hto, new_activity  # noqa: E402
from hto_common import IDENTIFIERS, add_provenance  # noqa: E402
from receptors2rdf import ConversionError, describe_compound  # noqa: E402

DOC_PAGE = "https://www.ebi.ac.uk/chembl/document_report_card/"
CLASS = {"EC50": "0000434", "IC50": "0000435"}
ACTION = {"EC50": "agonist (EC50)", "IC50": "antagonist (IC50)"}


def convert_chembl(json_path: pathlib.Path, targets_path: pathlib.Path, ids: dict, genes: dict, g: Graph, curator) -> int:
    d = json.loads(pathlib.Path(json_path).read_text())
    with open(targets_path) as fh:
        targets = {r["target_chembl_id"]: r for r in csv.DictReader(fh, delimiter="\t")}
    for t in targets.values():
        if t["symbol"] not in genes:
            raise ConversionError(f"chembl_targets.tsv: {t['symbol']} is not an HTO receptor gene")
    activity = new_activity(g, "receptors2rdf/chembl", curator, [URIRef("https://www.ebi.ac.uk/chembl/")])
    ver = d.get("chembl_version", "ChEMBL"); n = 0; errors = []
    for a in d["activities"]:
        t = targets.get(a["target_chembl_id"])
        if t is None:
            errors.append(f"activity {a['activity_id']}: target {a['target_chembl_id']} not in chembl_targets.tsv"); continue
        if a["standard_type"] not in CLASS:
            continue
        mid = a["molecule_chembl_id"]; key = f"chembl:{mid}"
        node = compound_node(key, ids) if key in ids and (ids[key].get("chebi") or ids[key].get("cid")) else URIRef(CHEMBL_CPD + mid)
        mol = d["molecules"].get(mid) or {}
        describe_compound(g, node, mol.get("pref_name") or mid, [f"ChEMBL:{mid}"])
        claim = EX[f"claim/chembl/{a['activity_id']}"]
        g.add((claim, RDF.type, hto(CLASS[a["standard_type"]])))
        g.add((claim, hto("0000601"), node)); g.add((claim, hto("0000609"), genes[t["symbol"]]))
        g.add((claim, hto("0000610"), Literal(ACTION[a["standard_type"]])))
        kind = f"p{a['standard_type']}" + ("" if (a.get("standard_relation") or "=") == "=" else " (bound)")
        g.add((claim, hto("0000611"), Literal(str(a["pchembl_value"]), datatype=XSD.decimal))); g.add((claim, hto("0000612"), Literal(kind)))
        stmt = (f"{ver} activity {a['activity_id']}: {a['standard_type']} {a.get('standard_relation') or '='} "
                f"{a.get('standard_value')} {a.get('standard_units') or ''} at {t['symbol']}. {a.get('assay_description') or ''}").strip()
        add_provenance(g, claim, stmt, DATABASE_RECORD, None)
        doc = a["document_chembl_id"]; info = d["documents"].get(doc) or {}
        sources = [URIRef(DOC_PAGE + doc)]
        if info.get("pubmed_id"):
            sources.append(URIRef(f"{IDENTIFIERS}pubmed:{info['pubmed_id']}"))
        elif info.get("doi"):
            sources.append(URIRef(f"https://doi.org/{info['doi']}"))
        for s in sources:
            g.add((claim, PROV.wasDerivedFrom, s)); g.add((claim, DCTERMS.source, s))
        g.add((claim, PROV.wasAttributedTo, AGENTS["chembl"])); g.add((claim, PROV.wasGeneratedBy, activity)); n += 1
    if errors:
        raise ConversionError("\n  ".join(errors))
    return n
```

- [ ] **Step 6: Run the unit tests (the shipped-json test still fails)**

Run: `$PYTHON -m pytest tests/test_kg_chembl.py -q`
Expected: 6 passed, 1 failed (`chembl_activities.json` absent).

- [ ] **Step 7: Fetch (network, ~10 min), resolve molecules (network, ~5 min), build**

```bash
$PYTHON scripts/kg/chembl_fetch.py
$PYTHON scripts/kg/resolve_compounds.py --chembl data/raw/kg/chembl_activities.json
$PYTHON scripts/kg/receptors2rdf.py --chembl data/raw/kg/chembl_activities.json
```
Expected: fetch ends `wrote … chembl_activities.json: ~700 activities, ~400 molecules, ~15 documents` (ledger the exact numbers; on 2026-11-02 the 27 targets held 146 EC50 and 551 IC50 rows before the pChEMBL filter); converter prints `296 GtoPdb claims, M ChEMBL claims`. Change the Makefile `kg` target's receptors line to `$(PYTHON) scripts/kg/receptors2rdf.py --chembl data/raw/kg/chembl_activities.json`.

- [ ] **Step 8: Run tests and commit**

Run: `$PYTHON -m pytest tests/test_kg_chembl.py tests/test_kg_receptors.py -q`
Expected: all pass.
```bash
git add scripts/kg/chembl_fetch.py scripts/kg/chembl_claims.py src/kg/chembl_targets.tsv src/kg/compound_ids.tsv data/raw/kg/chembl_activities.json kg/tastant-receptors.ttl Makefile tests/test_kg_chembl.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "kg: ChEMBL EC50/IC50 potency rows on the 27 human taste receptors as receptor ligand claims

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 8: SHACL shapes and the validation step

**Files:**
- Create: `shapes/claims.shacl.ttl`, `scripts/shacl_check.py`
- Modify: `Makefile` (`validate` runs `shacl_check.py`)
- Test: `tests/test_shacl.py`

**Interfaces:**
- Produces: `shacl_check.py [--ontology hto.owl] [--shapes shapes/claims.shacl.ttl] [GRAPH ...]` (default graphs: `data/rdf/*.ttl` + `kg/tastant-*.ttl`), exit 1 on any violation, prints `conforms: True/False` and one line per result; function `check(graphs: list[Path], ontology: Path, shapes: Path) -> tuple[bool, str, int]` returning (conforms, report text, number of focus nodes typed). Superclass typing per D-K7: for every `?x rdf:type ?c` in the data where `?c rdfs:subClassOf* HTO:0000440` in the ontology, add `?x rdf:type ?parent` for every parent up to `HTO:0000440`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_shacl.py
import pathlib, subprocess, sys, rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
HTO = "http://purl.obolibrary.org/obo/HTO_"
PREFIX = f"@prefix hto: <{HTO}> . @prefix prov: <http://www.w3.org/ns/prov#> . @prefix ex: <https://w3id.org/hto/data/> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n"
GOOD = PREFIX + """ex:c1 a hto:0000430 ; hto:0000601 <http://purl.obolibrary.org/obo/CHEBI_17992> ; hto:0000602 hto:0000111 ;
  hto:0000093 "s" ; hto:0000094 hto:0000245 ; prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366> ; prov:wasAttributedTo ex:agent/chemtastesdb .
ex:r1 a hto:0000434 ; hto:0000601 <http://purl.obolibrary.org/obo/CHEBI_46261> ; hto:0000609 <https://identifiers.org/hgnc/9584> ; hto:0000610 "agonist" ;
  hto:0000611 "5.68"^^xsd:decimal ; hto:0000612 "pEC50" ; hto:0000093 "s" ; hto:0000094 hto:0000245 ; prov:wasDerivedFrom <https://identifiers.org/pubmed:15723792> ; prov:wasAttributedTo ex:agent/gtopdb .
"""

def run(tmp_path, ttl):
    p = tmp_path / "g.ttl"; p.write_text(ttl)
    return subprocess.run([sys.executable, "scripts/shacl_check.py", str(p)], cwd=ROOT, capture_output=True, text=True)

def test_well_formed_claims_conform(tmp_path):
    r = run(tmp_path, GOOD); assert r.returncode == 0, r.stdout + r.stderr

def test_claim_without_evidence_type_is_reported(tmp_path):
    bad = GOOD.replace("hto:0000094 hto:0000245 ; prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366>", "prov:wasDerivedFrom <https://doi.org/10.5281/zenodo.15051366>")
    r = run(tmp_path, bad); assert r.returncode == 1 and "0000094" in r.stdout

def test_subclass_instances_are_checked_against_the_parent_shape(tmp_path):
    """D-K7: an HTO:0000434 instance must satisfy the HTO:0000433 and HTO:0000440 shapes."""
    bad = GOOD.replace('hto:0000609 <https://identifiers.org/hgnc/9584> ;', '')
    r = run(tmp_path, bad); assert r.returncode == 1 and "0000609" in r.stdout

def test_quality_outside_the_quality_block_is_reported(tmp_path):
    r = run(tmp_path, GOOD.replace("hto:0000602 hto:0000111", "hto:0000602 hto:0000241"))
    assert r.returncode == 1 and "0000602" in r.stdout

def test_potency_value_without_type_is_reported(tmp_path):
    r = run(tmp_path, GOOD.replace('hto:0000612 "pEC50" ;', ''))
    assert r.returncode == 1 and "potency" in r.stdout.lower()

def test_shipped_graphs_conform():
    r = subprocess.run([sys.executable, "scripts/shacl_check.py"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-3000:]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_shacl.py -q`
Expected: 6 failed (script absent).

- [ ] **Step 3: Write `shapes/claims.shacl.ttl`**

```turtle
@prefix sh:   <http://www.w3.org/ns/shacl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix hto:  <http://purl.obolibrary.org/obo/HTO_> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix shp:  <https://w3id.org/hto/shapes/> .

# Every taste claim (HTO:0000440 and, via scripts/shacl_check.py's superclass
# typing, every subclass instance) says what kind of evidence it rests on, in
# what words, and who asserted it.
shp:ClaimShape a sh:NodeShape ; sh:targetClass hto:0000440 ;
  sh:property [ sh:path hto:0000094 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ;
                sh:in ( hto:0000241 hto:0000242 hto:0000243 hto:0000244 hto:0000245 ) ;
                sh:message "claim needs exactly one HTO:0000094 evidence type from the closed list" ] ;
  sh:property [ sh:path hto:0000093 ; sh:minCount 1 ; sh:datatype xsd:string ;
                sh:message "claim needs an HTO:0000093 source statement" ] ;
  sh:property [ sh:path prov:wasAttributedTo ; sh:minCount 1 ; sh:nodeKind sh:IRI ;
                sh:message "claim needs prov:wasAttributedTo" ] .

# Database-derived claims must point at something resolvable.
shp:TastantClaimShape a sh:NodeShape ; sh:targetClass hto:0000430 , hto:0000432 ;
  sh:property [ sh:path hto:0000601 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ; sh:message "HTO:0000601 claim compound: exactly one IRI" ] ;
  sh:property [ sh:path hto:0000602 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ;
                sh:pattern "^http://purl\\.obolibrary\\.org/obo/HTO_00001[0-9]{2}$" ;
                sh:message "HTO:0000602 claim quality: exactly one HTO perceptual quality (HTO:00001xx)" ] ;
  sh:property [ sh:path prov:wasDerivedFrom ; sh:minCount 1 ; sh:nodeKind sh:IRI ; sh:message "tastant claim needs prov:wasDerivedFrom" ] .

shp:ReceptorClaimShape a sh:NodeShape ; sh:targetClass hto:0000433 ;
  sh:property [ sh:path hto:0000601 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ; sh:message "HTO:0000601 claim compound: exactly one IRI" ] ;
  sh:property [ sh:path hto:0000609 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ;
                sh:pattern "^https://identifiers\\.org/hgnc/[0-9]+$" ; sh:message "HTO:0000609 claim receptor: exactly one HGNC gene IRI" ] ;
  sh:property [ sh:path hto:0000610 ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:string ; sh:message "HTO:0000610 ligand action: exactly one string" ] ;
  sh:property [ sh:path hto:0000611 ; sh:maxCount 1 ; sh:datatype xsd:decimal ; sh:message "HTO:0000611 potency value must be one xsd:decimal" ] ;
  sh:property [ sh:path hto:0000612 ; sh:maxCount 1 ; sh:datatype xsd:string ; sh:message "HTO:0000612 potency type must be one string" ] ;
  sh:property [ sh:path prov:wasDerivedFrom ; sh:minCount 1 ; sh:nodeKind sh:IRI ; sh:message "receptor claim needs prov:wasDerivedFrom" ] ;
  sh:sparql [ sh:message "potency value and potency type must occur together" ;
              sh:select """SELECT $this WHERE {
                { $this <http://purl.obolibrary.org/obo/HTO_0000611> ?v . FILTER NOT EXISTS { $this <http://purl.obolibrary.org/obo/HTO_0000612> ?t } }
                UNION
                { $this <http://purl.obolibrary.org/obo/HTO_0000612> ?t . FILTER NOT EXISTS { $this <http://purl.obolibrary.org/obo/HTO_0000611> ?v } } }""" ] .

shp:InteractionObservationShape a sh:NodeShape ; sh:targetClass hto:0000410 ;
  sh:property [ sh:path hto:0000090 ; sh:minCount 2 ; sh:nodeKind sh:IRI ; sh:message "observation names at least two compounds (HTO:0000090)" ] ;
  sh:property [ sh:path hto:0000095 ; sh:minCount 1 ; sh:maxCount 1 ; sh:message "observation has one condition (HTO:0000095)" ] ;
  sh:property [ sh:path prov:wasDerivedFrom ; sh:minCount 1 ; sh:nodeKind sh:IRI ] .

shp:CompositionClaimShape a sh:NodeShape ; sh:targetClass hto:0000431 ;
  sh:property [ sh:path hto:0000601 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ] ;
  sh:property [ sh:path hto:0000603 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ] .

shp:ProfileEntryShape a sh:NodeShape ; sh:targetClass hto:0000400 ;
  sh:property [ sh:path hto:0000081 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ] ;
  sh:property [ sh:path hto:0000082 ; sh:minCount 1 ; sh:maxCount 1 ; sh:nodeKind sh:IRI ] .
```

- [ ] **Step 4: Write `scripts/shacl_check.py`**

```python
#!/usr/bin/env python3
"""Validate every instance graph against shapes/claims.shacl.ttl.

Shapes target HTO classes. Instance data is typed with the most specific class
(a rule class, HTO:0000434, ...), so before validating we add the superclasses
up to HTO:0000440 from hto.owl (D-K7) instead of running a reasoner. Exit 1 on
any violation; the report names the focus node, path and message."""
from __future__ import annotations
import argparse, pathlib, sys
import rdflib
from rdflib.namespace import RDF, RDFS
from pyshacl import validate

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTO = rdflib.Namespace("http://purl.obolibrary.org/obo/HTO_")
SH = rdflib.Namespace("http://www.w3.org/ns/shacl#")
ROOT_CLASS = HTO["0000440"]


def default_graphs() -> list[pathlib.Path]:
    return sorted((ROOT / "data" / "rdf").glob("*.ttl")) + sorted((ROOT / "kg").glob("tastant-*.ttl"))


def add_superclass_types(data: rdflib.Graph, ontology: rdflib.Graph) -> int:
    parents: dict[rdflib.URIRef, set] = {}
    def ancestors(c):
        if c in parents:
            return parents[c]
        out = set()
        for p in ontology.objects(c, RDFS.subClassOf):
            if isinstance(p, rdflib.URIRef):
                out.add(p); out |= ancestors(p)
        parents[c] = out; return out
    typed = 0
    for cls in set(data.objects(None, RDF.type)):
        if not isinstance(cls, rdflib.URIRef):
            continue
        anc = ancestors(cls)
        if ROOT_CLASS in anc or cls == ROOT_CLASS:
            for x in list(data.subjects(RDF.type, cls)):
                for p in anc:
                    if str(p).startswith(str(HTO)):
                        data.add((x, RDF.type, p))
                typed += 1
    return typed


def check(graphs: list[pathlib.Path], ontology: pathlib.Path, shapes: pathlib.Path) -> tuple[bool, str, int]:
    onto = rdflib.Graph(); onto.parse(ontology, format="xml")
    data = rdflib.Graph()
    for g in graphs:
        data.parse(g, format="turtle")
    typed = add_superclass_types(data, onto)
    shacl = rdflib.Graph(); shacl.parse(shapes, format="turtle")
    conforms, report_graph, _ = validate(data, shacl_graph=shacl, inference="none", abort_on_first=False, meta_shacl=False)
    lines = []
    for r in report_graph.subjects(RDF.type, SH.ValidationResult):
        focus = report_graph.value(r, SH.focusNode); path = report_graph.value(r, SH.resultPath); msg = report_graph.value(r, SH.resultMessage)
        lines.append(f"  {focus}  path={path}  {msg}")
    return conforms, "\n".join(sorted(lines)), typed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("graphs", nargs="*", type=pathlib.Path)
    ap.add_argument("--ontology", type=pathlib.Path, default=ROOT / "hto.owl")
    ap.add_argument("--shapes", type=pathlib.Path, default=ROOT / "shapes" / "claims.shacl.ttl")
    a = ap.parse_args()
    graphs = a.graphs or default_graphs()
    conforms, report, typed = check(graphs, a.ontology, a.shapes)
    print(f"shacl: {len(graphs)} graphs, {typed} claim nodes typed to their HTO superclasses, conforms: {conforms}")
    if not conforms:
        print(report); return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 5: Run the tests**

Run: `$PYTHON -m pytest tests/test_shacl.py -q`
Expected: 6 passed. If `test_shipped_graphs_conform` fails on an existing graph (for example a profile entry without a level), read the violation: if the shape is stricter than the converter's documented contract, loosen the shape and ledger why; if the data is wrong, fix the converter under TDD. Expect the shipped KG check to take under two minutes.

- [ ] **Step 6: Wire into `make validate` and commit**

Add `	$(PYTHON) scripts/shacl_check.py` as the last line of the `validate` target (after `validate.py`), and `shapes/claims.shacl.ttl` to the `kg` target's prerequisites is not needed (shapes are read at validate time).
Run: `make validate` → ends with `shacl: … conforms: True`.
```bash
git add shapes/claims.shacl.ttl scripts/shacl_check.py Makefile tests/test_shacl.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "qc: SHACL shapes for every claim class, run over all instance graphs in make validate

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 9: Competency questions over the KG, metrics, VoID

**Files:**
- Create: `queries/cq17.rq`, `queries/cq18.rq`, `queries/cq19.rq`, `queries/cq20.rq`, `scripts/kg/void.py`, `kg/void.ttl` (generated, committed)
- Modify: `scripts/validate.py` (`--kg` directory), `scripts/metrics.py` (KG tables), `docs/qa/metrics.md` (regenerated), `Makefile` (`metrics` depends on `kg`)
- Test: `tests/test_kg_queries.py`, extend `tests/test_queries.py` (count ≥ 20)

**Interfaces:**
- Consumes: `kg/tastant-chemtastes.ttl`, `kg/tastant-receptors.ttl`, the axiom from Task 1 (`HTO:0000015 ⊑ diplotype of gene some HGNC:9584`), `HTO:0000097 group defined by diplotype`.
- Produces: `validate.py --kg DIR` loads every `tastant-*.ttl` in DIR (default `kg/`) into the query graph; `metrics.py` writes two extra tables ("Tastant KG" and "Receptor claims by gene"); `void.py` writes `kg/void.ttl` with one `void:Dataset` per KG file.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_kg_queries.py
import pathlib, subprocess, sys, rdflib
ROOT = pathlib.Path(__file__).resolve().parent.parent

def kg_graph():
    g = rdflib.Graph(); g.parse(ROOT / "hto.owl", format="xml")
    for f in ("kg/tastant-chemtastes.ttl", "kg/tastant-receptors.ttl", "data/rdf/profiles.ttl"):
        g.parse(ROOT / f, format="turtle")
    return g

def test_cq17_showcase_reaches_compound_quality_and_groups():
    rows = list(kg_graph().query((ROOT / "queries" / "cq17.rq").read_text()))
    assert rows
    text = " ".join(str(v) for r in rows for v in r if v is not None)
    assert "thiourea bitterness" in text and "PAV/PAV" in text and "AVI/AVI" in text
    assert "phenylthiocarbamide" in text.lower() or "propylthiouracil" in text.lower()

def test_cq18_counts_claims_per_quality():
    rows = list(kg_graph().query((ROOT / "queries" / "cq18.rq").read_text()))
    by = {(str(r[0]), str(r[1])): int(r[2]) for r in rows}
    assert by[("bitterness", "present")] > 1500 and by[("sweetness", "present")] > 1200
    assert by[("sweetness", "absent")] > 250

def test_cq19_finds_present_absent_conflicts():
    rows = list(kg_graph().query((ROOT / "queries" / "cq19.rq").read_text()))
    assert rows and all(r[1] is not None for r in rows)

def test_cq20_finds_receptor_evidence_without_a_taste_claim():
    rows = list(kg_graph().query((ROOT / "queries" / "cq20.rq").read_text()))
    assert rows

def test_validate_loads_the_kg_and_passes_every_question():
    r = subprocess.run([sys.executable, "scripts/validate.py"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    for cq in ("cq17", "cq18", "cq19", "cq20"):
        assert f"PASS  {cq}" in r.stdout, r.stdout

def test_void_describes_both_files_with_licences():
    g = rdflib.Graph(); g.parse(ROOT / "kg" / "void.ttl", format="turtle")
    void = rdflib.Namespace("http://rdfs.org/ns/void#"); dct = rdflib.Namespace("http://purl.org/dc/terms/")
    ds = list(g.subjects(rdflib.RDF.type, void.Dataset)); assert len(ds) == 2
    lic = {str(o) for d in ds for o in g.objects(d, dct.license)}
    assert lic == {"https://creativecommons.org/licenses/by/4.0/", "https://creativecommons.org/licenses/by-sa/4.0/"}
    assert all(int(next(g.objects(d, void.triples))) > 1000 for d in ds)

def test_metrics_report_kg_rows():
    text = (ROOT / "docs" / "qa" / "metrics.md").read_text()
    assert "Tastant KG" in text and "tastant taste claims" in text and "receptor activation claims" in text
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_kg_queries.py -q`
Expected: 7 failed (query files absent, void absent, metrics lack rows).

- [ ] **Step 3: Write the four queries**

`queries/cq17.rq`:
```sparql
PREFIX hto:  <http://purl.obolibrary.org/obo/HTO_>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX prov: <http://www.w3.org/ns/prov#>

# Showcase. Which compounds activate TAS2R38, which perceptual quality that
# receptor detects, and which TAS2R38 diplotype groups therefore perceive those
# compounds differently? Walks KG1 (receptor activation claim) -> ontology
# (detected by receptor axiom, diplotype of gene axiom) -> taster groups.
SELECT ?compound (SAMPLE(?lbl) AS ?compoundLabel) ?action ?potency ?qualityLabel
       (GROUP_CONCAT(DISTINCT ?groupLabel; separator=" | ") AS ?groups) (SAMPLE(?source) AS ?aSource)
WHERE {
  ?claim rdf:type hto:0000434 ; hto:0000601 ?compound ; hto:0000609 ?gene ; hto:0000610 ?action .
  FILTER(?gene = <https://identifiers.org/hgnc/9584>)
  OPTIONAL { ?claim hto:0000611 ?potency }
  OPTIONAL { ?claim prov:wasDerivedFrom ?source }
  ?compound rdfs:label ?lbl .
  ?quality rdfs:subClassOf ?r . ?r owl:onProperty hto:0000062 ; owl:someValuesFrom ?gene .
  ?quality rdfs:label ?qualityLabel .
  ?diplotypeClass rdfs:subClassOf ?r2 . ?r2 owl:onProperty hto:0000613 ; owl:someValuesFrom ?gene .
  ?diplotype rdf:type ?diplotypeClass .
  ?group hto:0000097 ?diplotype ; rdfs:label ?groupLabel .
}
GROUP BY ?compound ?action ?potency ?qualityLabel
ORDER BY DESC(?potency)
```
`queries/cq18.rq`:
```sparql
PREFIX hto:  <http://purl.obolibrary.org/obo/HTO_>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

# How many compounds does the Tastant KG claim for each quality, present and absent?
SELECT ?qualityLabel ?polarity (COUNT(DISTINCT ?compound) AS ?n)
WHERE {
  VALUES (?cls ?polarity) { (hto:0000430 "present") (hto:0000432 "absent") }
  ?claim rdf:type ?cls ; hto:0000601 ?compound ; hto:0000602 ?quality .
  ?quality rdfs:label ?qualityLabel .
}
GROUP BY ?qualityLabel ?polarity
ORDER BY DESC(?n)
```
`queries/cq19.rq`:
```sparql
PREFIX hto:  <http://purl.obolibrary.org/obo/HTO_>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

# Where does the source literature disagree? A compound claimed both to elicit
# and not to elicit the same quality (different references in ChemTastesDB).
SELECT ?compound ?qualityLabel ?present ?absent
WHERE {
  ?present rdf:type hto:0000430 ; hto:0000601 ?compound ; hto:0000602 ?quality .
  ?absent  rdf:type hto:0000432 ; hto:0000601 ?compound ; hto:0000602 ?quality .
  ?quality rdfs:label ?qualityLabel .
}
ORDER BY ?qualityLabel ?compound
```
`queries/cq20.rq`:
```sparql
PREFIX hto:  <http://purl.obolibrary.org/obo/HTO_>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

# Receptor evidence without a taste claim: compounds shown to activate a receptor
# whose detected quality nobody has claimed for them. Candidates for tasting.
SELECT DISTINCT ?compound (SAMPLE(?lbl) AS ?compoundLabel) ?geneLabel ?qualityLabel
WHERE {
  ?claim rdf:type hto:0000434 ; hto:0000601 ?compound ; hto:0000609 ?gene .
  ?gene rdfs:label ?geneLabel .
  ?compound rdfs:label ?lbl .
  ?quality rdfs:subClassOf ?r . ?r owl:onProperty hto:0000062 ; owl:someValuesFrom ?g .
  ?gene rdfs:subClassOf* ?g .
  ?quality rdfs:label ?qualityLabel .
  FILTER NOT EXISTS {
    ?t rdf:type hto:0000430 ; hto:0000601 ?compound ; hto:0000602 ?q2 .
    ?quality rdfs:subClassOf* ?q2 .
  }
}
GROUP BY ?compound ?geneLabel ?qualityLabel
ORDER BY ?geneLabel ?compoundLabel
```

- [ ] **Step 4: Extend `scripts/validate.py`**

Add after the `--interactions` argument:
```python
    ap.add_argument("--kg", type=pathlib.Path, default=ROOT / "kg",
                    help="directory of tastant-*.ttl knowledge-graph files (default kg/)")
```
and after the interactions block:
```python
    kg_files = sorted(args.kg.glob("tastant-*.ttl")) if args.kg.exists() else []
    for f in kg_files:
        g.parse(f, format="turtle")
    if not kg_files:
        print(f"note: no tastant-*.ttl in {args.kg}; cq17-cq20 will be empty")
```
Update the docstring's first line to mention the KG files. In `tests/test_queries.py` change `>= 16` to `>= 20`.

- [ ] **Step 5: Extend `scripts/metrics.py`**

Before `out.write_text`, add:
```python
    kg = rdflib.Graph()
    for ttl in sorted((ROOT / "kg").glob("tastant-*.ttl")):
        kg.parse(ttl, format="turtle")
    if len(kg):
        P = lambda l: rdflib.URIRef(HTO + l)
        compounds = set(kg.objects(None, P("0000601")))
        chebi = sum(1 for c in compounds if str(c).startswith("http://purl.obolibrary.org/obo/CHEBI_"))
        pubchem = sum(1 for c in compounds if "pubchem.compound" in str(c))
        kg_rows = [("compounds (distinct nodes)", len(compounds)), ("  resolved to ChEBI", chebi),
                   ("  PubChem only", pubchem), ("  local or ChEMBL-only nodes", len(compounds) - chebi - pubchem),
                   ("tastant taste claims", len(set(kg.subjects(RDF.type, P("0000430"))))),
                   ("tastant taste absence claims", len(set(kg.subjects(RDF.type, P("0000432"))))),
                   ("receptor activation claims", len(set(kg.subjects(RDF.type, P("0000434"))))),
                   ("receptor inhibition claims", len(set(kg.subjects(RDF.type, P("0000435"))))),
                   ("receptor ligand claims (direction unstated)", len(set(kg.subjects(RDF.type, P("0000433"))))),
                   ("distinct PubMed sources", len({o for o in kg.objects(None, rdflib.URIRef("http://www.w3.org/ns/prov#wasDerivedFrom")) if "pubmed" in str(o)})),
                   ("distinct DOI sources", len({o for o in kg.objects(None, rdflib.URIRef("http://www.w3.org/ns/prov#wasDerivedFrom")) if "doi.org" in str(o)}))]
        lines += ["", "| Tastant KG | Count |", "|---|---|"] + [f"| {k} | {v} |" for k, v in kg_rows]
        by_gene = collections.Counter()
        for claim, gene in kg.subject_objects(P("0000609")):
            by_gene[str(gene).rsplit("/", 1)[1]] += 1
        labels = {str(s).rsplit("/", 1)[1]: str(l) for s, l in g.subject_objects(RDFS.label) if str(s).startswith("https://identifiers.org/hgnc/")}
        lines += ["", "| Receptor claims by gene | Count |", "|---|---|"] + \
                 [f"| {labels.get(k, k)} | {v} |" for k, v in by_gene.most_common()]
```

- [ ] **Step 6: Write `scripts/kg/void.py`**

```python
#!/usr/bin/env python3
"""Describe the KG files in VoID: triples, entities, licence, sources, version."""
from __future__ import annotations
import datetime, pathlib, sys
from rdflib import Graph, Literal, RDF, URIRef
from rdflib.namespace import DCTERMS, XSD
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kg_common import CC_BY, CC_BY_SA, CHEMBL_HOME, CHEMTASTES_DOI, EX, GTOPDB_HOME, KG, VOID, bind_kg  # noqa: E402

RAW_URL = "https://github.com/sunchang0124/human_taste_ontology/raw/main/kg/"
FILES = {
    "tastant-chemtastes.ttl": ("HTO Tastant KG: ChemTastesDB taste claims", CC_BY, [CHEMTASTES_DOI],
                               "Derived from ChemTastesDB v2.1 (Zenodo 10.5281/zenodo.15051366, CC BY 4.0)."),
    "tastant-receptors.ttl": ("HTO Tastant KG: receptor ligand claims", CC_BY_SA, [GTOPDB_HOME, CHEMBL_HOME],
                              "Derived from the IUPHAR/BPS Guide to PHARMACOLOGY (ODbL / CC BY-SA 4.0) and ChEMBL (CC BY-SA 3.0)."),
}


def main(out: pathlib.Path = KG / "void.ttl") -> int:
    v = Graph(); bind_kg(v)
    for name, (title, lic, sources, desc) in FILES.items():
        path = KG / name
        if not path.exists():
            continue
        d = Graph(); d.parse(path, format="turtle")
        ds = EX[f"dataset/{name.removesuffix('.ttl')}"]
        v.add((ds, RDF.type, VOID.Dataset)); v.add((ds, DCTERMS.title, Literal(title))); v.add((ds, DCTERMS.description, Literal(desc)))
        v.add((ds, DCTERMS.license, lic)); v.add((ds, VOID.dataDump, URIRef(RAW_URL + name)))
        v.add((ds, VOID.vocabulary, URIRef("http://purl.obolibrary.org/obo/hto.owl")))
        v.add((ds, VOID.triples, Literal(len(d), datatype=XSD.integer)))
        v.add((ds, VOID.entities, Literal(len(set(d.subjects())), datatype=XSD.integer)))
        v.add((ds, VOID.classes, Literal(len(set(d.objects(None, RDF.type))), datatype=XSD.integer)))
        v.add((ds, VOID.properties, Literal(len(set(d.predicates())), datatype=XSD.integer)))
        v.add((ds, DCTERMS.modified, Literal(datetime.date.today().isoformat(), datatype=XSD.date)))
        for s in sources:
            v.add((ds, DCTERMS.source, s))
    v.serialize(destination=out, format="turtle"); print(f"wrote {out}"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 7: Wire the Makefile and regenerate**

In `Makefile`: `kg` target gets a final line `$(PYTHON) scripts/kg/void.py`; change `metrics: validate` to `metrics: validate kg`.
Run: `make kg validate metrics`
Expected: `PASS  cq17 … cq20` lines, `0 failing`, `shacl: … conforms: True`, `wrote docs/qa/metrics.md`. Note cq17 rows (expect ≥ 5 TAS2R38 agonists) and cq20 rows in the ledger.

- [ ] **Step 8: Run the tests and commit**

Run: `$PYTHON -m pytest tests/test_kg_queries.py tests/test_queries.py -q`
Expected: all pass.
```bash
git add queries/cq17.rq queries/cq18.rq queries/cq19.rq queries/cq20.rq scripts/validate.py scripts/metrics.py scripts/kg/void.py kg/void.ttl docs/qa/metrics.md Makefile tests/test_kg_queries.py tests/test_queries.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "feat: showcase and KG competency questions (cq17–cq20), KG metrics, VoID description

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Task 10: Documentation and licence correspondence

**Files:**
- Create: `kg/README.md`, `docs/kg/chemtastesdb-licence-email.md`
- Modify: `README.md` (new "Knowledge graphs" section + quick-start line), `docs/findings.md` (§10), `docs/schema.md` (claim subclasses), `Makefile` (`test` depends on `kg`)
- Test: extend `tests/test_docs.py`

**Interfaces:** consumes the counts recorded in the ledger from Tasks 3–9 (`compound_ids.tsv` status counts, matched DOIs, claim counts, cq17/cq20 row counts).

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_docs.py`:
```python
def test_kg_readme_states_both_licences_and_the_evidence_caveat():
    text = (ROOT / "kg" / "README.md").read_text()
    assert "CC BY 4.0" in text and "CC BY-SA 4.0" in text
    assert "database record" in text and "ECO:0000311" in text
    assert "cq17" in text

def test_findings_has_a_kg_section_with_resolution_numbers():
    text = (ROOT / "docs" / "findings.md").read_text()
    assert "## 10." in text and "compound_ids.tsv" in text and "Crossref" in text
    assert "NonCommercial" in text          # the licence contradiction is on record

def test_root_readme_points_at_the_kg():
    text = (ROOT / "README.md").read_text()
    assert "kg/tastant-chemtastes.ttl" in text and "kg/tastant-receptors.ttl" in text and "make kg" in text
```

- [ ] **Step 2: Run them to verify they fail**

Run: `$PYTHON -m pytest tests/test_docs.py -q`
Expected: 3 new failures.

- [ ] **Step 3: Write `kg/README.md`**

Sections, in this order, each a short paragraph or table (fill numbers from the ledger, never from memory):
1. **What is here** — two files, what each contains, one sentence on why they are separate (licences).
2. **Licences and attribution** — table: file · licence · derived from (name, version, licence, URL/DOI) · how to cite. ChemTastesDB row quotes the readme's preferred citation (Rojas et al. 2022) and notes the Zenodo metadata says CC BY 4.0 while the readme text also lists NC/ND clauses; confirmation requested from the maintainer (see `docs/kg/chemtastesdb-licence-email.md`).
3. **Evidence model** — every claim carries `HTO:0000245 database record` (→ ECO:0000311 imported information): HTO did not re-read the primary papers; `prov:wasDerivedFrom` points at the Zenodo DOI, Crossref-matched reference DOIs, GtoPdb PMIDs/ligand pages and ChEMBL document pages so a reader can.
4. **How it was built** — the five scripts in order, which need the network, which caches they write; `make kg` rebuilds offline.
5. **Numbers** — pointer to `docs/qa/metrics.md` plus the compound-resolution table from `docs/kg/chemtastes-gaps.md`.
6. **Queries** — cq17 (showcase, with a 5-row excerpt of its output), cq18–cq20 in one line each, and the `validate.py` / `shacl_check.py` commands.
7. **Known limitations** — descriptor mapping drops intensity words; "tasteless" is modelled as absence of every basic taste; multiple ChEBI ids per CID take the first UniChem lists; ChEMBL patents cited by report card only; BitterDB not used.

- [ ] **Step 4: Write `docs/kg/chemtastesdb-licence-email.md`**

(Email draft kept privately; not in this repository.)
(Chang sends it; the plan only drafts it. Record in the ledger that the email is drafted, not sent.)

- [ ] **Step 5: Update `README.md`, `docs/findings.md`, `docs/schema.md`, `Makefile`**

`README.md`: a "Knowledge graphs" section after "Claims and evidence": the two files, licences, `make kg`, the showcase question in one sentence with a pointer to `kg/README.md`; add `make kg` to the quick start. `docs/findings.md` §10 "KG1 build notes (November 2026)": (a) ChemTastesDB licence contradiction and what was done (quote the NonCommercial/NoDerivatives sentence), (b) compound resolution table from `compound_ids.tsv` (db / smiles / ambiguous / none; ChEBI hits), (c) Crossref: N of 145 references matched automatically, examples of unmatched (books), (d) descriptor decisions that were judgement calls (acrid → pungency; "umami increased" skipped; tasteless → absence of basic taste), (e) GtoPdb/ChEMBL row counts and the 70 GtoPdb rows without a potency, (f) cq17 and cq20 row counts and what cq20's list means (candidates for tasting, not predictions), (g) what KG1 does not do (no concentrations from ChemTastesDB — it has none; no BitterDB). `docs/schema.md`: add the claim subclasses (0000432–0000435) and `claim receptor` / `diplotype of gene` to the Mermaid diagram. `Makefile`: `test: report validate metrics` already pulls `kg` through `metrics`; add `kg` to the `.PHONY` list if not done.

- [ ] **Step 6: Full suite, commit**

Run: `make test 2>&1 | tail -5`
Expected: 0 ROBOT violations, `0 failing`, `conforms: True`, pytest all passed (≈ 150).
```bash
git add kg/README.md docs/kg/chemtastesdb-licence-email.md README.md docs/findings.md docs/schema.md Makefile tests/test_docs.py
git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit -m "docs: Tastant KG README, licence record and maintainer email draft, findings §10, schema update

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

## Self-review (done while writing, 2026-11-02)

- **Spec coverage.** §4 bullets: source and descriptor mapping → Tasks 2, 5; absence claims → Tasks 1, 5; chemesthetic descriptors → Task 2 map; unmapped fails → Tasks 2, 5; database-record evidence + ECO:0000311 → Task 1; Zenodo DOI + Crossref DOIs → Tasks 4, 5; receptors file from GtoPdb + ChEMBL → Tasks 6, 7; identifier resolution with committed cache → Task 3; showcase cq17 + diplotype axiom → Tasks 1, 9; SHACL → Task 8; outputs (VoID, README, metrics, gap report) → Tasks 5, 9, 10. §10 R6 → Task 10 email + findings; R7 → Task 3 resume-from-cache.
- **Placeholders.** None: every step has its code, command and expected output. The two "fill from the ledger" instructions (Task 10) name the exact ledger entries they consume.
- **Type consistency.** `compound_node(key, ids, fallback_cid)` is used identically in Tasks 2, 5, 6, 7; `read_gtopdb` returns `(version, rows, fieldnames)` in Tasks 6 and 7; `ConversionError` and `describe_compound` are imported by `chembl_claims` from `receptors2rdf` (no circular import: `receptors2rdf` imports `chembl_claims` lazily inside `main`). `EVIDENCE["database record"]` and `DATABASE_RECORD = "0000245"` agree.
- **Review Focus.** All five lines have their test in the owning task (3, 2+5, 6, 5, 7).
- **Known soft spots for the executor to rule on:** the exact present/absent counts in Task 5 Step 4 depend on the map rows for `non-sweet` and `tasteless`; the UniChem `inchikey` request type name; GtoPdb's current version string; whether `sh:sparql` without `sh:prefixes` is accepted by pyshacl 0.40 (full IRIs are used so it should be). Each is a one-line ruling if it differs.
