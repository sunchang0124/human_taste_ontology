# HTO v2 Publication, Evaluation and Paper Implementation Plan (plan 4 of 4)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make HTO v2 and its two knowledge graphs a citable, resolvable, documented resource, produce the evaluation the paper reports, and write the ESWC 2027 Resources-track paper.

**Architecture:** Three strands that meet in the paper. (a) Release: stable IRIs that resolve, a versioned release, generated documentation, a DOI. (b) Evaluation: every number the paper quotes is produced by a script into `docs/evaluation/` or `docs/qa/` and pinned by a test. (c) Paper: LNCS, 15 pages, in its own directory, with a script that fails when a number in the text disagrees with the generated files.

**Tech Stack:** as plans 1–3 (Python 3.11 venv, rdflib, pytest, ROBOT 1.9.10, Java 21), plus WIDOCO (jar, pinned in `scripts/setup.sh`), the OOPS! and FOOPS! web services (network, marked steps), LaTeX `llncs` class.

**Spec:** `docs/superpowers/specs/2026-10-15-hto-v2-eswc-design.md` — §3.6 (OOPS!/FOOPS!), §3.7, §6 items 2–4 and 6, §7, §8, §10 risks R3–R5.

## Dates (checked 2026-11-25 against the ESWC 2027 call)

Abstract **10 Dec 2026**, full paper **17 Dec 2026**, both 23:59 AoE. Rebuttal 26–29 Jan 2027, notification 19 Feb 2027. Before Task 10 starts, read the Resources-track page itself (`2027.eswc-conferences.org/calls/papers-resource-track`) for page limit, anonymity and the resource-availability statement, and record what it says in the ledger (risk R5).

| By | Done |
|---|---|
| 28 Nov | Tasks 1–3 (clean-ups, IRIs, release files); w3id PR filed by Chang |
| 2 Dec | Tasks 4–6 (docs site, structural quality, comparison table); expert packet sent by Chang |
| 6 Dec | Tasks 7–8 (literature coverage, human stamps folded in); Zenodo deposit by Chang |
| 10 Dec | Task 10 abstract and title submitted by Chang |
| 15 Dec | Task 10 full draft; expert responses folded in or R4 fallback written |
| 17 Dec | Submitted by Chang |

## Global Constraints

- Everything in the Global Constraints of plans 1–3 holds: 0 ROBOT violations; label + definition + source on every term; obsolete, never delete; no citation and no number from memory; `make test` green before every commit; one commit per task.
- **Every number in the paper comes from a generated file** (`docs/qa/metrics.md`, `docs/evaluation/*.md`, `kg/void.ttl`). The paper is never the first place a number is written.
- **Nothing leaves the machine without Chang.** Pushing the branch, making the repository public, the w3id pull request, GitHub Pages, Zenodo, BioPortal, LOV, the OBO Foundry issue, emails to reviewers and the EasyChair submission are done by Chang, from files this plan prepares. Each such step is marked **(Chang)**.
- A related-work claim about another resource (what it covers, its licence) is entered only with the URL or DOI it was read from, in the same step.
- The paper states limits plainly: synthetic tasting data, KG1 is database-record evidence, KG2 is small and selected, rows awaiting a human check are not in the graph.

## Decisions recorded while planning

- **D-P1 Term IRIs move to w3id now.** `http://purl.obolibrary.org/obo/HTO_…` does not resolve: HTO is not registered with the OBO Foundry, and a Resources-track reviewer will click a term IRI. Spec §3.7 already chose `https://w3id.org/hto/` with the OBO-style local names kept. The move is one prefix: terms become `https://w3id.org/hto/HTO_0000001`, the ontology IRI `https://w3id.org/hto/hto.owl`, version IRI `https://w3id.org/hto/2026-12-01/hto.owl`; instance data stays at `https://w3id.org/hto/data/`. **This is the largest risk in the plan; Chang confirms before Task 2 starts.** If Chang declines, Task 2 shrinks to the version IRI and the paper says the term IRIs await OBO registration.
- **D-P2 Imported terms keep their own IRIs** (PATO, ChEBI, OBI, IAO, ECO, UO, HGNC). Only the `HTO_` namespace moves.
- **D-P3 Release version is `2026-12-01`,** tagged `v2.0.0`. Zenodo archives the tag.
- **D-P4 Literature coverage replaces nothing.** It is a measured statement of how many taste descriptors used in recent sensory papers HTO has a term for, with the misses listed. It makes no claim that HTO is complete.
- **D-P5 Expert review has a written fallback.** If fewer than two reviewers answer by 12 Dec, the paper reports the self-audit of risk R4 and says so.
- **D-P6 The paper lives in `paper/`** in this repository (LNCS sources, figures, the number-check script), unless Chang prefers their `~/papers/` and Overleaf setup; decided at Task 10 Step 1.

## Review Focus

1. **A term IRI that no longer matches after the namespace move** (a query, a SHACL shape, an SSSOM mapping, a test constant, a KG file still on the old prefix). → Task 2 `test_no_obo_hto_iri_remains_anywhere`.
2. **A w3id redirect that points at a file the release does not contain.** → Task 3 `test_every_htaccess_target_exists`.
3. **A number in the paper that drifted from the build.** → Task 10 `check_numbers.py` exits non-zero and names the line.
4. **A comparison-table cell with no source.** → Task 6 `test_every_comparison_cell_has_a_source`.
5. **A descriptor counted as covered because a substring matched** ("sweet" inside "bittersweet", "salt" inside "basalt"). → Task 7 `test_coverage_matches_whole_descriptors_only`.

## File map

| Path | Responsibility | Task |
|---|---|---|
| `scripts/hto_common.py`, templates, queries, shapes, mappings, tests | one namespace constant; everything else follows | 2 |
| `CITATION.cff`, `SUSTAINABILITY.md`, `.zenodo.json`, `docs/release/w3id/.htaccess`, `docs/release/checklist.md` | release identity and the files Chang submits | 3 |
| `docs/widoco/` , `docs/index.html` | generated documentation for GitHub Pages | 4 |
| `docs/qa/oops.md`, `docs/qa/foops.md`, `docs/qa/reasoning.md` | structural quality reports | 5 |
| `docs/evaluation/comparison.tsv`, `comparison.md` | resource comparison with a source per cell | 6 |
| `data/raw/coverage/papers.tsv`, `descriptors.tsv`, `scripts/coverage.py`, `docs/evaluation/coverage.md` | literature coverage study | 7 |
| `docs/evaluation/expert-review/` | packet, form, responses, summary | 9 |
| `paper/` | LNCS sources, figures, `check_numbers.py` | 10 |

---

### Task 1: Clean-ups the paper depends on

Small defects recorded as deferred in the ledgers of plans 1–3 that would be visible to a reviewer of the resource.

**Files:** as each item names; tests in the existing test files.

- [ ] **Step 1:** Read the "minor (deferred)" lines of the three ledgers (`docs/superpowers/plans/*.ledger.md` and plan 3's final report). For each, decide fix or leave, one line each in this plan's ledger. Fix at least: obsoleted terms get `IAO:0100001 term replaced by`; the Makefile comment that is now false; `HTO:0000610` definition says the action word may be inferred from the measure type; HTML entities in receptor source statements; whatever plan 3's review left as deferred and touches a number or a definition.
- [ ] **Step 2:** Each fix test-first in the file that owns it. `make test` green.
- [ ] **Step 3:** **(Chang)** confirm ORCID `0000-0001-8325-8848` in `src/curators.tsv`; send the ChemTastesDB licence email (`docs/kg/chemtastesdb-licence-email.md`).
- [ ] **Step 4: Commit** `fix: deferred minors from plans 1–3 that a resource reviewer would see`.

### Task 2: Namespace move (D-P1)

**Files:** Modify `scripts/hto_common.py` (`HTO_NS = "https://w3id.org/hto/HTO_"`, `hto()` and `curie_to_iri()` use it), the ROBOT prefix declarations in `Makefile`, `src/report_profile.txt` if it names the base, every `queries/*.rq`, `shapes/claims.shacl.ttl`, `mappings/*.sssom.tsv` curie map, `scripts/*.py` and `tests/*.py` that hold the literal prefix; regenerate every built file.
**Test:** `tests/test_namespace.py`.

**Interfaces:** Produces `hto_common.HTO_NS: str`, the only place the prefix is written in Python. Tests and scripts import it.

- [ ] **Step 1: Failing tests.**
  - `test_no_obo_hto_iri_remains_anywhere`: no file under `hto.owl hto.obo hto.json kg/ data/rdf/ queries/ shapes/ mappings/ scripts/ src/ tests/` contains `purl.obolibrary.org/obo/HTO_` (history under `docs/superpowers/` and `docs/findings.md` §1–§10 is exempt and listed in the test).
  - `test_ontology_and_version_iri`: `hto.owl` has ontology IRI `https://w3id.org/hto/hto.owl` and `owl:versionIRI` `https://w3id.org/hto/2026-12-01/hto.owl`.
  - `test_imported_terms_keep_their_iris`: `PATO_0001241`, `CHEBI_24431`, `IAO_0000030` are still under `purl.obolibrary.org/obo/`.
  - `test_curie_hto_still_expands`: `curie_to_iri("HTO:0000111")` is `https://w3id.org/hto/HTO_0000111`.
- [ ] **Step 2:** Run → fail.
- [ ] **Step 3:** Change the prefix declaration ROBOT uses for `HTO:` (the `--prefix` argument in the Makefile), the constant, then the literals in queries, shapes, SSSOM curie maps and tests by a single reviewed search-and-replace. Rebuild: `make build kg validate metrics`.
- [ ] **Step 4:** `make test` → 0 violations, 24 questions pass, SHACL conforms, all tests pass. The OBO file keeps `HTO:` ids via an `idspace` line; check `hto.obo` loads in `robot convert` both ways.
- [ ] **Step 5: Commit** `refactor: HTO term IRIs move to https://w3id.org/hto/ (OBO-style local names kept)`.

### Task 3: Release identity and submission files

**Files:** Create `CITATION.cff`, `SUSTAINABILITY.md`, `.zenodo.json`, `docs/release/w3id/.htaccess`, `docs/release/w3id/README.md`, `docs/release/checklist.md`; modify `README.md`; test `tests/test_release.py`.

- [ ] **Step 1: Failing tests.** `test_citation_cff_is_valid_and_names_version_and_licences` (version `2.0.0`, date `2026-12-01`, CC BY 4.0 for ontology and KG files, MIT for code, the two KG licences as plan 2 recorded them); `test_zenodo_json_lists_every_released_file_licence`; `test_every_htaccess_target_exists` (each redirect target path exists in the repository at the tag: `hto.owl`, `hto.obo`, `hto.json`, `kg/*.ttl`, `docs/widoco/index.html` after Task 4, and content negotiation sends `text/html` to the documentation and RDF types to the files); `test_sustainability_names_maintainer_cadence_and_issue_policy`.
- [ ] **Step 2:** Write the files. `.htaccess` follows the w3id.org conventions for an ontology with versioned IRIs and a `data/` path that redirects to the KG files' raw URLs. `checklist.md` is the ordered list of what Chang does, each with the exact file to upload or text to paste: push and make public; w3id pull request; enable Pages; tag `v2.0.0`; Zenodo (GitHub integration, `.zenodo.json`); BioPortal upload; LOV suggestion; OBO Foundry new-ontology issue.
- [ ] **Step 3:** `make test`. **Commit** `release: citation, sustainability, Zenodo metadata, w3id redirect rules, submission checklist`.
- [ ] **Step 4: (Chang)** push, make the repository public, file the w3id pull request (R3: file early; it needs a maintainer's merge).

### Task 4: Generated documentation

**Files:** Modify `scripts/setup.sh` (pinned WIDOCO jar, with its sha256), `Makefile` (target `docs-site`); create `docs/widoco/` (generated, committed), `docs/index.html` (landing page linking ontology docs, KG README, metrics, queries); export `docs/schema.md`'s diagram to `docs/figures/schema.svg`; test `tests/test_docs_site.py`.

- [ ] **Step 1: Failing tests:** `test_widoco_index_names_every_hto_class` (every HTO class label in `hto.owl` occurs in the generated cross-reference); `test_landing_page_links_resolve_locally`; `test_schema_svg_exists_and_names_group_result_claim`.
- [ ] **Step 2:** `make docs-site`. Record the WIDOCO version in the ledger. If WIDOCO cannot be fetched or fails on Java 21, fall back to `robot export` tables plus a hand-written `docs/index.html`, and ledger the ruling.
- [ ] **Step 3: Commit** `docs: WIDOCO documentation, landing page and schema figure`. **(Chang)** enable GitHub Pages on `/docs`.

### Task 5: Structural quality

**Files:** Create `scripts/qa/oops.py`, `scripts/qa/foops.py`, `scripts/qa/reasoning.py`, `docs/qa/oops.md`, `docs/qa/foops.md`, `docs/qa/reasoning.md`; `Makefile` target `qa-external` (network, not in `test`); test `tests/test_qa_reports.py`.

- [ ] **Step 1 (network):** `oops.py` posts `hto.owl` to the OOPS! REST service and writes the pitfalls by code, level and affected element, with the service date. `foops.py` does the same for FOOPS! once the w3id IRI resolves (it tests a published IRI; if the redirect is not merged yet, run it on the raw GitHub URL and say so in the report, then re-run). `reasoning.py` times `robot reason --reasoner ELK` over five runs and writes median and range with the machine description.
- [ ] **Step 2:** For each OOPS! pitfall rated critical or important: fix it in the templates test-first, or write in `oops.md` why it does not apply (for example punning that the QC query already rules out). Re-run and keep both the first and the final report.
- [ ] **Step 3: Tests:** `test_oops_report_has_no_unexplained_critical_pitfall`; `test_qa_reports_carry_a_service_date_and_ontology_version`.
- [ ] **Step 4: Commit** `qa: OOPS!, FOOPS! and reasoning-time reports`.

### Task 6: Comparison table

**Files:** Create `docs/evaluation/comparison.tsv`, `scripts/evaluation/comparison_md.py`, `docs/evaluation/comparison.md`; test `tests/test_evaluation.py`.

**Interfaces:** `comparison.tsv` columns: `resource  dimension  value  source  read_on  note`. Resources (spec §6.3): W3C wine ontology, Organoleptic and Sensory Ontology (Naravane and Lange 2017), FoodOn, PATO, NCIT, ChemTastesDB, BitterDB, FlavorDB2, HTO. Dimensions: taste qualities modelled as perceptions; tasting event; receptors; genotype; graded evidence per claim; open licence (the licence string). `value` ∈ `yes`, `partial`, `no`, or the licence string; `source` is a URL or DOI.

- [ ] **Step 1: Failing tests:** `test_every_comparison_cell_has_a_source` (no empty `source`, every `read_on` a date, 9 × 6 cells present); `test_hto_row_is_derived_from_the_build` (the HTO row's cells are computed from `hto.owl` and the KG files, not typed).
- [ ] **Step 2 (network):** Fill one resource at a time, reading the ontology file or the documentation named in `source`. A `partial` needs a `note` that says what is and is not there. `docs/findings.md` §1 (prior-art search) and `docs/pato-gap-report.md` already hold verified material for PATO, FoodOn and NCIT; re-read their sources rather than copying conclusions.
- [ ] **Step 3: Commit** `eval: sourced comparison with eight related resources`.

### Task 7: Literature coverage

**Files:** Create `data/raw/coverage/papers.tsv` (`pmid pmcid year journal title access`), `data/raw/coverage/descriptors.tsv` (`pmid descriptor locator hto_term match note`), `scripts/coverage.py`, `docs/evaluation/coverage.md`; test `tests/test_coverage.py`.

**Interfaces:** `match` ∈ `exact` (label or exact synonym), `broader` (HTO has only a parent), `none`, `out of scope` (aroma, texture, appearance, hedonic words the spec excludes; `note` says which). `coverage.py` → `coverage(descriptors_path) -> dict` with counts per `match` and the list of `none` descriptors by frequency.

- [ ] **Step 1: Failing tests:** `test_coverage_matches_whole_descriptors_only`; `test_every_descriptor_row_has_a_locator_and_a_registered_paper`; `test_report_counts_equal_the_sheet`; `test_out_of_scope_rows_say_why`.
- [ ] **Step 2 (network): Select the papers by a stated rule,** recorded in `coverage.md` before any is read: a PubMed query for human sensory descriptive analysis of taste, 2021–2026, open access in the BioC subset, sorted by date, first 30 whose full text contains a descriptor list or lexicon table. Record the query string and the hit count. `make verify-citations` covers `papers.tsv`.
- [ ] **Step 3:** For each paper, enter the taste-relevant descriptors of its lexicon table or attribute list, as printed, with locator. Map each to an HTO term or `none`. The same checker idea as plan 3 applies: `scripts/kg/check_published.py`'s `occurs` confirms each descriptor string is in the fetched text.
- [ ] **Step 4:** Report: coverage of in-scope descriptors (exact, broader, none) with the denominator stated, the most frequent misses, and what was added to the lexicon as a result (each addition through the template with label, definition and source, test-first) versus left as a known gap.
- [ ] **Step 5: Commit** `eval: literature coverage of HTO qualities against 30 recent sensory papers`.

### Task 8: Fold in the human checks

- [ ] **Step 1: (Chang)** compare the unstamped rows listed in `docs/kg/perception-gaps.md` with the papers and type `human:CS:<date>` into `checked` for each row that agrees; correct any that do not (a corrected row is re-read, not just re-typed).
- [ ] **Step 2:** `make kg validate metrics`; refresh the counts in `docs/findings.md` §11 and `kg/README.md` from `docs/qa/metrics.md`; `make test`. **Commit** `kg: human-checked rows enter the perception graph (<n> claims)`.
- [ ] **Step 3:** If the rows are not checked by 6 Dec, the paper reports the graph as it is and gives the number awaiting a check.

### Task 9: Expert review

**Files:** Create `scripts/evaluation/review_sample.py`, `docs/evaluation/expert-review/packet.md`, `form.csv`, `README.md`; later `responses/`, `summary.md`; test `tests/test_expert_review.py`.

- [ ] **Step 1:** `review_sample.py --seed 20261201` draws a stratified sample and writes the packet: 20 lexicon terms (label, definition, parent), 15 KG1 claims (5 per claim type), 15 KG2 claims (5 per type), 9 interaction rules with their observations, each as a plain sentence with its source link. The form asks, per item: correct / incorrect / unclear, and a comment. Test: `test_sample_is_reproducible_and_stratified`.
- [ ] **Step 2: (Chang)** name 2–3 sensory or taste-genetics scientists and send the packet with a cover note (drafted in `README.md`), asking for answers by 9 Dec.
- [ ] **Step 3:** Enter responses as received under `responses/`; `summary.md` reports agreement per item type and every item marked incorrect with what was changed. Fix what the reviewers found, test-first.
- [ ] **Step 4 (fallback, D-P5):** if fewer than two respond by 12 Dec, write the self-audit of risk R4 against ISO 5492 vocabulary and one published sensory lexicon, cite both, and say in the paper that external review is pending.
- [ ] **Step 5: Commit** `eval: expert review packet` and later `eval: expert review results`.

### Task 10: The paper

**Files:** Create `paper/main.tex`, `paper/sections/*.tex`, `paper/references.bib`, `paper/figures/`, `paper/check_numbers.py`, `paper/Makefile`.

**Interfaces:** `check_numbers.py` reads `paper/numbers.tsv` (`key value source_file pattern`) and the `.tex` files; every `\num{key}` in the text must have a row, and each row's value must equal what `pattern` extracts from `source_file`. Exit 1 naming key, expected and found.

- [ ] **Step 1:** Decide the location (D-P6) with Chang; read the Resources-track page and record page limit, anonymity and required statements. Set up `llncs`.
- [ ] **Step 2: Abstract and title** (due 10 Dec): the gap, the chain *tastant → receptor → genotype → reported percept*, what is released (ontology, two KGs, counts from `metrics.md`), where (w3id IRI, DOI), licence. **(Chang)** submits it.
- [ ] **Step 3: Sections** as spec §7: 1 Introduction and the gap; 2 Related resources (Task 6 table); 3 Requirements and competency questions (24 questions, grouped; `cq16`, `cq17`, `cq21` shown); 4 Ontology design (schema figure); 5 Evidence model (five evidence types, ECO mappings, the citation-verification episode told as method); 6 The two KGs and how they were built (the check rule and its limits; the corpus finding that few papers tabulate); 7 Evaluation (questions, SHACL, OOPS!/FOOPS!, reasoning time, coverage, expert review); 8 Availability, sustainability, limitations. Resource-links block after the abstract.
- [ ] **Step 4:** Every reference in `references.bib` is resolved (`make verify-citations` reads the `pmid`/`doi` fields) and its abstract read against the sentence that cites it.
- [ ] **Step 5:** `python paper/check_numbers.py` → 0 mismatches; `make -C paper` builds within the page limit. Run the `academic-humanizer` skill over the prose; it changes no number or citation.
- [ ] **Step 6: (Chang)** read, revise, submit by 17 Dec.

## Self-review notes

- **Spec coverage:** §3.6 OOPS!/FOOPS! → Task 5; §3.7 namespace, WIDOCO, Zenodo, BioPortal, OBO request, LOV, SVG, CITATION, SUSTAINABILITY → Tasks 2–4 and the checklist; §6.2 → Task 5; §6.3 → Task 6; §6.4 → Task 9; §6.6 → Task 7; §7 → Task 10; R3 → dates table and Task 3 Step 4; R4 → D-P5; R5 → Dates.
- **Not in this plan:** new curation for KG2 beyond the human checks; BitterDB; any change to KG1's sources; a SPARQL endpoint (the files, VoID and queries are the access route; say so in the paper).
- **Cut order if time runs out,** least damaging first: WIDOCO (fall back to the landing page); BioPortal, LOV and the OBO issue (after submission); expert review (D-P5 fallback); literature coverage reduced to 15 papers. The namespace move, the DOI, the comparison table and the number check are not cut.
