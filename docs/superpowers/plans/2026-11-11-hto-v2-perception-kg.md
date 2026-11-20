# HTO v2 Perception-evidence KG Implementation Plan (plan 3 of 4)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build KG2, the Perception-evidence KG: group-level results of published human taste psychophysics (thresholds, intensity ratings, PROP taster-status distributions, mixture ratings) as HTO claims, every value carrying the table or passage it was read from and a recorded check against the source.

**Architecture:** One curation sheet per paper under `data/raw/published/`, plus one study registry. A sheet row is one printed number with its group, stimulus, statistic, unit, locator and the cell exactly as printed. A network-only checker confirms each printed cell occurs in the fetched full text and stamps the row; rows that cannot be machine-checked wait for a human stamp. An offline converter turns stamped rows into `kg/perception.ttl` and lists everything it left out in a gap report. SHACL, four competency questions, metrics and VoID extend the plan 2 machinery.

**Tech Stack:** Python 3.11 venv at `.venv/` (rdflib 7.6, pytest 9.1, pyshacl 0.40.2), ROBOT 1.9.10 via `make`. Network only in marked steps: NCBI eutils, PMC BioC API (`https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json/PMC<id>/unicode`), OLS4.

**Spec:** `docs/superpowers/specs/2026-10-15-hto-v2-eswc-design.md` — §5 (revised 2026-11-11) is what this plan implements; §6 items 1 and 5; §10 risks R2 and R8.

## Global Constraints

- Everything in plan 1's and plan 2's Global Constraints still holds: 0 ROBOT report violations; every HTO term has label + `IAO:0000115` + `IAO:0000119`; OBO IRIs for terms, `https://w3id.org/hto/data/` for instances; obsolete, never delete; one commit per task via `git -c user.name="Chang Sun" -c user.email="chang.sun@maastrichtuniversity.nl" commit`, ending with the attribution lines the session supplies.
- Run everything from the repo root after `source scripts/env.sh`. The shell's bare `python` is broken; always use `$PYTHON`.
- **No number and no citation from memory.** A PMID enters `studies.tsv` only after `make verify-citations` resolves it and its title has been read. A value enters a sheet only by being copied from full text fetched in that step, together with the cell as printed.
- **Values are recorded as printed.** No unit conversion, no back-transformation, no averaging across groups, no reading values off figures. A transformed or adjusted statistic is named as such in `statistic`.
- **No source text in the repository.** Fetched full texts stay under `tmp/` (git-ignored). The sheets hold numbers, short cell strings and locators only; table captions and running text are not copied. Several source papers are author manuscripts or publisher copyright.
- **Unstamped rows never reach the graph.** A row with an empty `checked` column is left out and named in `docs/kg/perception-gaps.md`. Malformed input (unknown statistic, unknown compound, unknown quality, value without unit) is an error that names the file and physical line, and produces no graph.
- **The build never needs the network.** `make kg` reads sheets and committed maps only.
- Evidence type on every KG2 claim is `HTO:0000241 literature` (ECO:0000269): the curator read the table. This is the difference from KG1's `database record`.
- ID blocks: claim classes `0000436–0000439`, scale class `0000306`, properties `0000614–0000629`.

## Decisions recorded while planning

- **D-V1 The corpus is what tabulates, not what the spec named.** Scouting on 2026-11-10 examined about 400 full texts. Bufe 2005 (PMID:15723792) and Aoki 2023 (PMID:37242298) give per-diplotype values in figures only; Kim 2003 (PMID:12595690) and Hayes 2008 (PMID:18209019) have no open full text. The corpus is the 24 papers in the table below. Spec §5 is revised to say so.
- **D-V2 A published group result is a claim.** New class `HTO:0000436 group result claim` ⊑ `HTO:0000440 taste claim`, with three subclasses. The existing datum classes (`HTO:0000009`, `HTO:0000010`, `HTO:0000006`) describe one taster's measurement and stay for the tasting-sheet data; a group mean is a statement a paper makes, so it carries evidence type, source statement and PROV like every other claim, and the SHACL claim shape applies to it unchanged.
- **D-V3 One row is one printed number.** A table cell "0.579 ± 0.10" is one row: value 0.579, dispersion 0.10, `printed` = `0.579 ± 0.10`. The checker searches the fetched text for `printed`, so a mistyped digit fails mechanically.
- **D-V4 Two kinds of stamp.** `machine:<date>` is written by the checker when `printed` is found in text fetched from the BioC API. `human:<initials>:<date>` is typed by a person who compared the row with the paper, for sources BioC does not serve (PMC pages outside the open-access subset, publisher pages). The two Oxford University Press papers were transcribed through a summarising fetch and are `human` rows by definition.
- **D-V5 Groups are local nodes.** A study group is `https://w3id.org/hto/data/study/pmid<id>/group/<slug>`, typed `HTO:0000222`, `HTO:0000223` or `HTO:0000220`. It links to a diplotype individual only when its label is exactly one of the three the ontology names (PAV/PAV, PAV/AVI, AVI/AVI). Rare diplotypes (AAI/AVI), pooled groups ("PAV/AVI or AVI/AVI") and two-site haplotypes (AV/PA) get a local `HTO:0000015` individual carrying the printed label and no link to a named one.
- **D-V6 Mixture rows are intensity claims with an agent.** A rating of a target in a mixture is a `group intensity claim` with `mixture agent` (compound) and `mixture condition` (the agent's concentration as printed). The baseline is the row for the same study, group, target compound and concentration with no agent. The link to a rule class is `explained by interaction`-style: property `supports rule` from the claim to the rule class, set by the sheet, checked by the converter against the rule's agent and target qualities.
- **D-V7 Ranks and figure-only values are excluded; step scores are kept and labelled.** Mean ranks (Mennella 2014, the paired-comparison part of Mennella 2015) are not intensities. The Korean threshold study reports step scores 0–6; they ship with `unit` = `step score (0-6, 6 = lowest concentration)` so no query can mistake them for concentrations.
- **D-V8 Compounds follow plan 2's node policy by a committed map.** `src/kg/published_compounds.tsv` maps the names used in sheets to ChEBI CURIEs, each resolved through OLS4 in Task 2. Compounds need not be in the ontology's import module; instance data may point at any ChEBI IRI (findings §9).
- **D-V9 The v1 published-data path is retired.** `scripts/published2rdf.py`, `data/raw/published_tas2r38_prop.csv`, `data/rdf/published.ttl` and `tests/test_published.py` are removed in Task 4. Aoki 2023 stays in `studies.tsv` with status `figure-only` and appears in the gap report with its reason.
- **D-V10 Licence.** `kg/perception.ttl` is CC BY 4.0: it contains extracted facts and HTO's own curation, not source text.

## Corpus (from scouting, 2026-11-10)

Scouting records with the transcribed rows are in `tmp/kg2/family{1,2,3}_*.md` and fetched sources in `tmp/kg2/src/` on the planning machine. They are a starting point only: `tmp/` is not committed, so each curation task re-fetches and re-reads.

| Family | PMID | PMCID | What it tabulates | Rows | Check |
|---|---|---|---|---|---|
| 1 | 38213886 | PMC10782009 | PROP intensity (LMS) at 3 concentrations + disk, by diplotype, Italy | 9–12 | machine |
| 1 | 17662150 | PMC1964760 | PROP filter-paper gVAS, median/IQR, two-site haplotypes, UK children | 5 | machine |
| 1 | 22130969 | PMC3341826 | PTC dilution score by diplotype incl. rare, Cameroon and Kenya | 6 | human |
| 1 | 20980355 | PMC3020389 | PROP threshold category counts for 13 diplotypes, USA | 13 | human |
| 1 | 29878085 | PMC6108389 | PTC 256 µmol/L intensity (LMS) | 4 | human |
| 1 | 26562612 | PMC4830631 | PTC intensity, 13-point scale, PAV/PAV vs pooled | 2 | machine |
| 1 | 15547448 | PMC1397913 | PROP detection threshold (mM) by diplotype, text | 3 | human |
| 1 | 25634331 | PMC4322864 | PROP filter-paper gLMS by diplotype, text, USA 45+ | 3 | machine |
| 1 | 34117880 | PMC8306723 | PTC strip gLMS median [IQR] by diplotype, UK | 4 | human |
| 2 | 33050242 | PMC7600934 | sucrose × citric/tartaric acid, 9-point scale, China and Denmark | 4 | machine |
| 2 | 40707491 | PMC12289946 | sucrose × citric acid time-intensity Imax | 30 + 6 baselines | machine |
| 2 | 25381313 | PMC4270254 | sucrose on five bitter agents, adult gLMS | 5 | human |
| 2 | 38147162 | PMC10808002 | FeSO4 metallic with sucrose, citric acid, NaCl | 6 | human |
| 3 | 28465539 | PMC5431007 | PROP NT/MT/ST, Cagliari | 6 | machine |
| 3 | 31480416 | PMC6770641 | PROP taster/non-taster, NZ children | 2 | machine |
| 3 | 23401219 | PMC3661723 | PROP taster/non-taster, NYC children | 2 | machine |
| 3 | 35807758 | PMC9268619 | PROP taster/non-taster, Poland | 6 | machine |
| 3 | 35645524 | PMC9108853 | PROP NT/MT/ST, Bengaluru mothers | 3 | machine |
| 3 | 29436203 | PMC5823837 | detection + recognition step scores, 5 tastes, Seoul | 30 | machine |
| 3 | 30992699 | PMC6451031 | sucrose threshold, Italy/Mexico/Saudi Arabia children | 11 | machine |
| 3 | 36387604 | PMC9663310 | MSG detection threshold (mM), Kuala Lumpur children | 8 | machine |
| 3 | 34828985 | PMC8619387 | detection thresholds (g/L), 5 tastes, NZ women | 15 | machine |
| 3 | 27120614 | PMC4848709 | sucrose detection + recognition (mM), Melbourne | 2 | machine |
| 3 | 26633761 | PMC4679349 | sucrose detection (mM), Philadelphia children, text | 3 | machine |

Known traps recorded by the scouts, each to be settled in the row's `note`: PMID:38213886 swaps the PROP-disk and NaCl-disk labels between its Tables 1 and 2 (hold the three disk rows back unless the paper itself resolves it); PMID:31480416 misprints the non-taster percentage as "(144)" (record counts only); PMID:38147162 values are Yeo–Johnson-transformed; PMID:25381313 values are least-squares means and the text and table differ slightly (use the table); PMID:30992699 prints no unit; PMID:25634331 prints the disk as "1.0 M PROP" and PMID:26562612 prints "PTC (180 mM)" (record as printed, flag in `note`).

## Review Focus

1. **A typed value that differs from the paper by one digit.** The checker must fail that row, naming file, line and the `printed` string it could not find, and must not stamp it. → Task 3 `test_printed_cell_not_in_source_is_not_stamped`.
2. **A group label that looks like a named diplotype but is not** ("PAV/AVI or AVI/AVI", "AAI/AVI", "AV/PA"). It must get a local diplotype individual and never `HTO:0000037–0000039`. → Task 4 `test_pooled_and_rare_diplotypes_get_local_individuals`.
3. **An unstamped row.** It must be absent from the graph and present in the gap report with its file and line. → Task 4 `test_unstamped_row_is_excluded_and_listed`.
4. **A dispersion without its kind, or a value without a unit.** Both are errors, not defaults. → Task 2 `test_dispersion_needs_a_type_and_value_needs_a_unit`.
5. **The same group named in several rows of one study with different n.** One group node, and conflicting sizes are an error naming both lines; a size given on one row and blank on another is fine. → Task 4 `test_conflicting_group_sizes_are_an_error`.

## File map

| Path | Responsibility | Task |
|---|---|---|
| `src/templates/profiles.tsv`, `properties.tsv`, `scales.tsv` | claim classes, properties, one scale class | 1 |
| `data/raw/published/studies.tsv` | one row per paper: identifiers, population, access route, status | 2 |
| `data/raw/published/pmid<id>.csv` | one row per printed number | 2 (format), 5–7 (content) |
| `src/kg/published_compounds.tsv` | sheet compound name → ChEBI CURIE | 2 |
| `scripts/kg/published_sheet.py` | read and validate studies and sheets | 2 |
| `scripts/kg/check_published.py` | fetch full text, confirm printed cells, stamp rows | 3 |
| `scripts/kg/published2rdf.py`, `kg/perception.ttl`, `docs/kg/perception-gaps.md` | stamped rows → claims; gap report | 4 |
| `shapes/claims.shacl.ttl`, `scripts/shacl_check.py`, `scripts/validate.py`, `Makefile` | shapes for the new classes; include the new graph | 8 |
| `queries/cq21.rq`–`cq24.rq`, `scripts/metrics.py`, `scripts/kg/void.py` | questions, counts, dataset description | 9 |
| `kg/README.md`, `README.md`, `docs/findings.md` §11, `docs/schema.md` | documentation | 10 |

---

### Task 1: Ontology terms for group results

**Files:**
- Modify: `src/templates/profiles.tsv`, `src/templates/properties.tsv`, `src/templates/scales.tsv`
- Test: `tests/test_kg_perception_ontology.py`

**Interfaces:**
- Produces (labels and parents are exact; write each definition in the house style, source `HTO:0000000`):

| ID | Label | Kind | Parent / domain → range |
|---|---|---|---|
| HTO:0000436 | group result claim | class | ⊑ HTO:0000440 |
| HTO:0000437 | group threshold claim | class | ⊑ HTO:0000436 |
| HTO:0000438 | group intensity claim | class | ⊑ HTO:0000436 |
| HTO:0000439 | taster status distribution claim | class | ⊑ HTO:0000436 |
| HTO:0000306 | category intensity scale | class | ⊑ HTO:0000008 |
| HTO:0000614 | reported for group | object | 0000436 → 0000220 |
| HTO:0000615 | reported in study | object | 0000436 → 0000017 |
| HTO:0000616 | summary value | data | 0000436, xsd:decimal |
| HTO:0000617 | summary statistic | data | 0000436, xsd:string |
| HTO:0000618 | dispersion value | data | 0000436, xsd:decimal |
| HTO:0000619 | dispersion type | data | 0000436, xsd:string |
| HTO:0000620 | value unit | data | 0000436, xsd:string |
| HTO:0000621 | group size | data | 0000220, xsd:integer |
| HTO:0000622 | source locator | data | 0000436, xsd:string |
| HTO:0000623 | stimulus form | data | 0000436, xsd:string |
| HTO:0000624 | measurement method | data | 0000436, xsd:string |
| HTO:0000625 | mixture agent | object | 0000438 → CHEBI:24431 |
| HTO:0000626 | mixture condition | data | 0000438, xsd:string |
| HTO:0000627 | claim taster status | object | 0000439 (no range: the object is a status class, as with `claim quality`) |
| HTO:0000628 | threshold kind | data | 0000437, xsd:string |
| HTO:0000629 | supports rule | object | 0000438 (no range: the object is a rule class) |

- Also: widen the domain of `HTO:0000606 concentration value` and `HTO:0000607 concentration unit` from `HTO:0000430` to `HTO:0000440`, so a group result can state the stimulus concentration.
- The rating scale of an intensity claim is named in `HTO:0000620 value unit` (for example `gLMS (0-100)`, `9-point category scale`). `HTO:0000054 on scale` is not used: its domain is `rating`, a single taster's datum.

- [ ] **Step 1: Write the failing tests** in `tests/test_kg_perception_ontology.py`, parsing `hto.owl` once per module:
  - `test_group_result_classes_sit_under_taste_claim`: 0000437, 0000438, 0000439 each have 0000436 as asserted parent, and 0000436 has 0000440.
  - `test_new_properties_have_the_declared_kind_and_domain`: a table of the sixteen properties above with kind and domain; ranges checked where the table gives one; 0000627 and 0000629 have no `rdfs:range`.
  - `test_concentration_properties_now_cover_every_claim`: domain of 0000606 and 0000607 is 0000440.
  - `test_every_new_term_has_label_definition_and_source`.
- [ ] **Step 2: Run** `$PYTHON -m pytest tests/test_kg_perception_ontology.py -q` → all fail (terms absent).
- [ ] **Step 3: Add the rows** to the three templates. `tests/test_profiles_ontology.py` has a property table that pins the old domain of 0000606/0000607; update it in the same step.
- [ ] **Step 4: Run** `make build report` then the new tests plus `tests/test_profiles_ontology.py tests/test_kg_ontology.py tests/test_qc.py` → pass, 0 report violations.
- [ ] **Step 5: Commit** `feat: group result claim classes and properties for the perception KG`.

### Task 2: Sheet format, study registry, compound map

**Files:**
- Create: `data/raw/published/studies.tsv`, `src/kg/published_compounds.tsv`, `scripts/kg/published_sheet.py`
- Test: `tests/test_kg_published_sheet.py`

**Interfaces:**
- `studies.tsv` columns: `pmid pmcid doi first_author year journal country population n_total access status note`. `access` ∈ `bioc`, `pmc-html`, `publisher`. `status` ∈ `curated`, `figure-only`, `no-full-text`, `excluded`. Bibliographic cells are filled from eutils esummary output, not typed.
- Sheet `pmid<id>.csv` columns (comment lines starting `#` are skipped, as in the profile sheet):
  `group_label, group_kind, n, result_type, threshold_kind, quality, compound, concentration, concentration_unit, stimulus_form, agent, agent_condition, rule, taster_status, method, statistic, value, dispersion, dispersion_type, unit, locator, printed, checked, note`
  - `group_kind` ∈ `diplotype`, `status`, `population`.
  - `result_type` ∈ `threshold`, `intensity`, `status distribution`.
  - `threshold_kind` ∈ `detection`, `recognition`, `unspecified`; required for `threshold`, empty otherwise.
  - `quality`: HTO quality label or CURIE; required for `threshold` and `intensity`.
  - `compound`, `agent`: a name in `published_compounds.tsv`.
  - `concentration` with `concentration_unit` ∈ `mM`, `µM` (the two units the ontology imports), for a stimulus in solution only. Any other dose (a strip in mg, a disk soaked in a stated solution) is written as printed in `stimulus_form` (for example `filter paper disk, 50 mM`) and the two concentration columns stay empty. A concentration without a unit is an error.
  - `taster_status`: `PROP non-taster`, `PROP medium taster`, `PROP super-taster`, or `PROP taster` (tasters pooled; see Step 3); required for `status distribution`.
  - `statistic` ∈ `mean`, `median`, `geometric mean`, `least-squares mean`, `mean of transformed ratings`, `count`, `percentage`.
  - `dispersion_type` ∈ `SD`, `SE`, `IQR`, `range`, `unstated`.
  - `rule`: an interaction rule CURIE; allowed only when `agent` is set.
  - `checked`: empty, `machine:YYYY-MM-DD`, or `human:<initials>:YYYY-MM-DD`.
- `published_compounds.tsv` columns: `name chebi label_at_ols verified_on`.
- Produces, in `scripts/kg/published_sheet.py`:
  - `class SheetError(Exception)` — message lists every problem as `<file>:<line>: <text>`.
  - `load_studies(path: Path = RAW / "studies.tsv") -> dict[str, dict]` keyed by PMID string.
  - `load_compounds(path: Path = SRC / "published_compounds.tsv") -> dict[str, str]` name → CURIE.
  - `read_sheet(path: Path, compounds: dict[str, str]) -> list[Row]` where `Row` is a dataclass with one attribute per column plus `pmid: str` (from the file name) and `line: int`; `value`, `dispersion`, `concentration` are `Decimal | None`, `n` is `int | None`. Raises `SheetError` after reading the whole file.
  - `sheet_paths(raw: Path = RAW) -> list[Path]` — sorted `pmid*.csv`.

- [ ] **Step 1: Write the failing tests** with sheets written to `tmp_path`:
  - `test_valid_row_parses_to_typed_fields`: value `"0.579"` → `Decimal("0.579")`, n `"18"` → 18, pmid from file name `pmid15547448.csv`.
  - `test_dispersion_needs_a_type_and_value_needs_a_unit`: a row with `dispersion` and empty `dispersion_type`, and a row with `value` and empty `unit`, both raise `SheetError` naming their lines.
  - `test_unknown_statistic_compound_and_quality_are_errors`, one message per problem, all reported together.
  - `test_threshold_needs_a_kind_and_distribution_needs_a_status`.
  - `test_rule_without_agent_is_an_error`.
  - `test_checked_stamp_format`: `machine:2026-11-12` and `human:CS:2026-11-12` accepted; `yes` rejected.
  - `test_shipped_registry_and_map_are_well_formed`: every `studies.tsv` row has a numeric PMID, a known `access` and `status`; every compound CURIE matches `^CHEBI:\d+$`; every `curated` study has a sheet and every sheet has a study row.
- [ ] **Step 2: Run** → fail (module missing).
- [ ] **Step 3: Implement the module, then fill `studies.tsv`** (network): for the 24 corpus PMIDs plus the four the spec named (15723792, 37242298, 12595690, 18209019; status `figure-only` or `no-full-text` with the reason in `note`), take pmid/doi/author/year/journal from esummary. `PROP taster` is not an ontology class: the sheet value maps to `HTO:0000011 taster status` with the printed label kept on the claim, because a two-way taster/non-taster split does not say medium or super.
- [ ] **Step 4: Fill `published_compounds.tsv`** (network): resolve each name through OLS4 (`https://www.ebi.ac.uk/ols4/api/search?q=<name>&ontology=chebi&exact=true`) and record the label OLS returns. Names needed: 6-propyl-2-thiouracil, phenylthiocarbamide, sucrose, sodium chloride, citric acid, tartaric acid, quinine, caffeine, urea, denatonium benzoate, monosodium glutamate, iron(2+) sulfate. Reuse the CURIEs already in `src/external_terms.tsv` where the compound is imported.
- [ ] **Step 5 (network): Extend `verify_citations.py`** to also collect the bare numbers in the `pmid` column of `studies.tsv` (its existing scan looks for `PMID:` strings). Run `$PYTHON scripts/verify_citations.py --record` and read every title printed for the new PMIDs against the corpus table; 0 unresolved.
- [ ] **Step 6: Run** the tests → pass. **Commit** `kg: curation sheet format, study registry and compound map for the perception KG`.

### Task 3: Source checker

**Files:**
- Create: `scripts/kg/check_published.py`
- Modify: `Makefile` (target `verify-published`, not part of `test`)
- Test: `tests/test_kg_check_published.py`

**Interfaces:**
- Consumes: `read_sheet`, `load_studies`, `sheet_paths`.
- Produces:
  - `normalise(text: str) -> str` — NFKC, every whitespace run to one space, the minus signs U+2212 and U+2013 to `-`, non-breaking and thin spaces to a space.
  - `source_text(pmcid: str, cache: Path = ROOT / "tmp" / "published") -> str` — BioC JSON, all passage texts joined, fetched once and cached under `tmp/published/`.
  - `check_sheet(path: Path, text: str, today: str) -> tuple[int, list[str]]` — for each row with an empty `checked` whose study has `access == "bioc"`: if `normalise(row.printed)` occurs in `normalise(text)`, write `machine:<today>` into that row of the CSV, preserving every other byte of the file; otherwise add `<file>:<line>: printed cell '<printed>' not found in PMC<id>`. Returns (rows stamped, failures). Rows already stamped and rows of non-`bioc` studies are untouched.
  - CLI: `check_published.py [sheet ...]` — exit 1 if any failure; prints, per non-`bioc` study, how many rows await a human stamp.

- [ ] **Step 1: Write the failing tests** (no network: pass `text` directly):
  - `test_printed_cell_found_is_stamped_in_place`: after the call the CSV row's `checked` is `machine:2026-11-12` and comment lines and other rows are byte-identical.
  - `test_printed_cell_not_in_source_is_not_stamped`: `printed` = `0.579 ± 0.10`, text contains `0.597 ± 0.10` → one failure naming file, line and the string; `checked` stays empty.
  - `test_whitespace_and_minus_variants_match`: text `0.579 ± 0.10` and `−0.3` match `0.579 ± 0.10` and `-0.3`.
  - `test_human_rows_are_left_alone`: study `access` = `pmc-html` → no stamp, no failure, counted as awaiting.
  - `test_existing_stamp_is_not_overwritten`.
- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Run** → pass.
- [ ] **Step 5: Commit** `kg: checker that confirms each printed cell against the fetched full text`.

### Task 4: Converter and gap report; retire the v1 path

**Files:**
- Create: `scripts/kg/published2rdf.py`, `tests/test_kg_published2rdf.py`
- Delete: `scripts/published2rdf.py`, `data/raw/published_tas2r38_prop.csv`, `data/rdf/published.ttl`, `tests/test_published.py`
- Modify: `Makefile` (drop the `published2rdf.py` line from `validate`; add the new converter to `kg` before `void.py`), `scripts/validate.py` (drop `--published`)

**Interfaces:**
- Consumes: `Row`, `read_sheet`, `load_studies`, `load_compounds`, `sheet_paths`; from `hto_common`: `add_provenance`, `load_curator`, `curie_to_iri`, `hto`, `bind_all`; from `kg_common`: `bind_kg`, `new_activity`.
- Produces: `convert(raw: Path, out: Path, gaps: Path) -> tuple[int, int]` (claims written, rows left out); CLI with defaults `data/raw/published`, `kg/perception.ttl`, `docs/kg/perception-gaps.md`.
- Graph shape:
  - Study `…/data/study/pmid<id>`: `a HTO:0000017`; `rdfs:label` "<first_author> <year>, <journal>"; `dcterms:source` and `prov:wasDerivedFrom` the PubMed IRI; `rdfs:comment` the `population` cell; `dcterms:spatial` the `country` cell.
  - Group `…/study/pmid<id>/group/<slug>`: type by `group_kind` (`diplotype` → 0000222, `status` → 0000223, `population` → 0000220); `rdfs:label` the printed label; `HTO:0000621` n when given; for `diplotype`, `HTO:0000065 has diplotype` → 0000037/38/39 on an exact label match after stripping a leading "TAS2R38 ", else a local `…/study/pmid<id>/diplotype/<slug>` typed 0000015 with the label.
  - Claim `…/study/pmid<id>/result/<line>`: type 0000437/0000438/0000439; 0000614 group; 0000615 study; 0000616 value; 0000617 statistic; 0000620 unit; 0000622 locator; optional 0000618+0000619, 0000601 compound, 0000602 quality, 0000606 concentration with 0000607 unit (`mM` → UO:0000063, `µM` → UO:0000064), 0000623 stimulus form, 0000624 method; 0000625 agent; 0000626 agent condition; 0000629 rule; 0000627 status; 0000628 threshold kind; `rdfs:comment` the `note`; provenance by `add_provenance(g, claim, f"PMID:{pmid}", "0000241", curator)`.
- Gap report sections: studies not curated (status and note from `studies.tsv`); rows awaiting a stamp (file, line, locator); counts per family.

- [ ] **Step 1: Write the failing tests** on fixture sheets in `tmp_path`:
  - `test_threshold_row_becomes_a_group_threshold_claim` — every triple in the shape above for one PROP detection-threshold row, including evidence type 0000241 and the PubMed IRI.
  - `test_pooled_and_rare_diplotypes_get_local_individuals` — labels `PAV/AVI or AVI/AVI`, `AAI/AVI`, `AV/PA` never yield 0000037–0000039; `PAV/PAV` and `TAS2R38 PAV/PAV` yield 0000037.
  - `test_unstamped_row_is_excluded_and_listed` — one stamped, one unstamped row → one claim; the gap report names the unstamped row's file and line.
  - `test_conflicting_group_sizes_are_an_error` — n 18 and n 20 for one group label → `SheetError` naming both lines; n 18 and blank → one group, size 18.
  - `test_mixture_row_carries_agent_condition_and_rule`, and `test_rule_target_must_match_the_row_quality` — rule 0000415 (target sourness) on a sweetness row is an error.
  - `test_distribution_row_carries_status_and_count`.
  - `test_converter_writes_no_graph_when_any_sheet_is_malformed`.
  - `test_output_is_byte_stable` — two runs give identical files.
- [ ] **Step 2: Run** → fail. **Step 3: Implement**; the rule's target and agent qualities come from the `SC` restriction columns of `src/templates/interactions.tsv` through `template_rows`.
- [ ] **Step 4: Remove the v1 files**, the Makefile line and the `--published` option; `grep -rn "published.ttl\|published_tas2r38\|test_published" --include="*.py" --include="Makefile" --include="*.md" .` and fix what it finds outside `docs/superpowers/` (those are history).
- [ ] **Step 5: Run** the new tests and `make test` → green. With no sheets yet the converter writes a graph of study nodes only and a gap report listing all 24 as awaiting curation; that is the expected state.
- [ ] **Step 6: Commit** `kg: published-results converter and gap report; retire the v1 published-data path`.

### Tasks 5–7: Curation

One task per family, same steps. Task 5: family 1 (9 papers). Task 6: family 3 (11 papers). Task 7: family 2 (4 papers).

**Files:** Create `data/raw/published/pmid<id>.csv` per paper; modify `studies.tsv` (`status` → `curated`).

- [ ] **Step 1 (network): Fetch** each paper's full text to `tmp/published/` by its `access` route. Read the table or passage the corpus table names.
- [ ] **Step 2: Write the sheet**, one row per printed number, `printed` copied from the fetched text (not retyped), `locator` as the paper numbers it ("Table 2", "Results, section 3.2"). Settle each known trap in `note`. Leave `checked` empty.
- [ ] **Step 3 (network): Run** `$PYTHON scripts/kg/check_published.py data/raw/published/pmid<id>.csv`. A failure means the row is wrong: re-read and fix, never loosen the checker.
- [ ] **Step 4: For `pmc-html` and `publisher` papers**, list the rows for Chang in the task report with locator and printed cell. They stay unstamped, so they stay out of the graph, until they stamp them `human:CS:<date>`. Do not stamp on their behalf.
- [ ] **Step 5: Run** `make kg` and `$PYTHON -m pytest tests/test_kg_published_sheet.py tests/test_kg_published2rdf.py -q`. Record claim and held-back counts in the ledger.
- [ ] **Step 6: Commit** `kg: curate <family> — <n> papers, <m> rows (<k> awaiting a human check)`.

Family 2 specifics (Task 7): set `rule` on mixture rows — sucrose on acid sourness 0000415, acid on sucrose sweetness 0000416, sucrose on quinine/urea/denatonium 0000411, on caffeine 0000412, on PROP 0000413, sucrose/citric acid/NaCl on FeSO4 metallic 0000422/0000423/0000424. Enter the alone baselines as rows without `agent`. Leave out all rank rows. Tartaric-acid rows carry rule 0000416 or 0000415 as the direction dictates and say "tartaric acid" in `agent`/`compound`.

### Task 8: SHACL and build wiring

**Files:** Modify `shapes/claims.shacl.ttl`, `scripts/shacl_check.py`, `scripts/validate.py`, `Makefile`; test `tests/test_shacl.py`, `tests/test_kg_published2rdf.py`.

- [ ] **Step 1: Write the failing tests:**
  - `test_group_result_without_locator_or_unit_violates`, `test_dispersion_value_and_type_must_occur_together`, `test_threshold_claim_needs_kind_compound_and_quality`, `test_distribution_claim_needs_a_status` — fixture graphs in `tests/test_shacl.py`.
  - `test_shipped_perception_graph_conforms` and `test_every_shipped_claim_comes_from_a_stamped_row` (count of claims equals count of stamped sheet rows).
- [ ] **Step 2: Add shapes:** `shp:GroupResultShape` on 0000436 — exactly one each of 0000614, 0000615, 0000616 (xsd:decimal), 0000617, 0000620, 0000622; `prov:wasDerivedFrom` min 1; a `sh:sparql` constraint pairing 0000618 with 0000619. `shp:GroupThresholdShape` on 0000437 — one 0000628 in (`detection`, `recognition`, `unspecified`), one 0000601, one 0000602. `shp:StatusDistributionShape` on 0000439 — one 0000627.
- [ ] **Step 3: Widen the globs:** `shacl_check.default_graphs` and `validate.py` read `kg/tastant-*.ttl` and `kg/perception.ttl`.
- [ ] **Step 4: Run** `make validate` → SHACL conforms; tests pass. **Commit** `qc: SHACL shapes for group result claims; perception graph in validate`.

### Task 9: Competency questions, metrics, VoID

**Files:** Create `queries/cq21.rq`–`cq24.rq`; modify `scripts/metrics.py`, `scripts/kg/void.py`, `tests/test_kg_queries.py`, `tests/test_docs.py`.

- [ ] **Step 1: Write the queries**, each with the header comment style of `cq17.rq`:
  - `cq21` (the chain on published data): for compounds with a TAS2R38 activation claim in KG1, the group results in KG2 for that compound by groups defined by a TAS2R38 diplotype — compound, diplotype label, study, statistic, value, unit, locator. Matches compounds by node; say so in the header.
  - `cq22`: for each interaction rule with KG2 support, the target's rating alone and in mixture from the same study and group, with agent condition and locator.
  - `cq23`: PROP taster-status distributions by study population — status, count or percentage, group size, country.
  - `cq24`: detection thresholds for sucrose in concentration units across populations (filters out step scores by unit).
- [ ] **Step 2: Tests** in `tests/test_kg_queries.py` (reuse the session-scoped graph fixture; add `perception.ttl` to it): each query returns rows; `cq21` rows name only PROP or PTC and only diplotype-defined groups; `cq24` returns no row whose unit contains `step score`.
- [ ] **Step 3: Metrics:** a "Perception KG" table — studies curated, studies examined and left out (by status), group threshold / intensity / distribution claims, rows awaiting a human check, claims by check kind (machine, human), countries. `void.py`: a third `void:Dataset` for `perception.ttl`, CC BY 4.0, `dcterms:modified` from the latest stamp date in the sheets so a rebuild is tree-clean.
- [ ] **Step 4: Run** `make test` → 0 violations, 0 failing CQs, SHACL conforms, all tests pass. **Commit** `feat: competency questions cq21–cq24, perception KG metrics and VoID`.

### Task 10: Documentation

**Files:** Modify `kg/README.md`, `README.md` ("Knowledge graphs", quick start count of questions), `docs/findings.md` (new §11; correct §3 and §7, which say the published re-annotation has no numbers), `docs/schema.md`; test `tests/test_docs.py`.

- [ ] **Step 1: Tests:** `test_readme_names_the_perception_graph_and_its_check_rule`; `test_findings_section_11_counts_match_metrics` (the claim counts quoted in §11 equal those in `docs/qa/metrics.md`).
- [ ] **Step 2: Write** from the generated counts, never from the corpus table above. §11 must state: how many full texts were examined and how few tabulate (D-V1, with the four named papers and why each is out); the two-stamp rule and how many claims rest on each; the traps found in the sources (swapped labels, misprinted percentage, transformed values) and how each was handled; what KG2 does not do (no figure reading, no unit conversion, no cross-study comparability, selected rather than representative samples, no sub-Saharan African PROP data found in open full text).
- [ ] **Step 3: Run** `make test`. **Commit** `docs: perception KG README, findings §11, schema update`.

## Self-review notes

- **Spec coverage:** §5 scope and three families → Tasks 5–7; model → Task 1 and Task 4; curation sheet and `scripts/kg/published2rdf.py` → Tasks 2 and 4; `make verify-citations` before a sheet merges → Task 2 Step 5; outputs `kg/perception.ttl` and VoID → Tasks 4 and 9; §6.1 new questions on real data including the chain question → Task 9 (`cq21`); §6.5 SHACL → Task 8. Zenodo DOI is plan 4.
- **Not in this plan:** reading values off figures; contacting authors for Aoki's or Bufe's numbers; the paywalled papers (Chang may obtain Kim 2003, Hayes 2008, Calò 2011, Khataan 2009 through the library and add sheets later with `human` stamps — the format already allows it).
