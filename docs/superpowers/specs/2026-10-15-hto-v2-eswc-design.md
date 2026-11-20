# HTO v2 — ontology overhaul and two knowledge graphs for ESWC 2027

Date: 2026-10-15 · Owner: Chang Sun · Status: design approved (chat, 2026-10-15) · Branch: `feat/v2-eswc`

Target: ESWC 2027 Resources track, Limassol, 23–27 May 2027. Abstract 10 Dec 2026,
full paper 17 Dec 2026, 23:59 AoE. 15 pages plus references.

## 1. Purpose

HTO v1 (BioHackathon 2026, two days) is a small, well-argued, honestly documented
ontology with no real data behind it, a prior-art search limited to OBO/OLS, PURLs
that do not resolve, and no evidence of use. Submitted as is, a Resources-track
reviewer would reject it on scale, validation and availability.

v2 turns HTO into the schema of a populated, evidence-graded knowledge base of human
taste. The thesis of the paper:

> HTO is the first ontology that connects the full causal chain of human taste —
> tastant → receptor → genotype → reported percept — with every claim carrying
> graded evidence. Two open knowledge graphs instantiate it: a Tastant KG of ~4000
> compounds and a Perception-evidence KG of published human psychophysics results.

The citation-fabrication episode recorded in `docs/findings.md` §4 becomes the
motivating anecdote for the evidence model, not a buried confession.

## 2. Decisions taken (2026-10-15)

| # | Question | Decision |
|---|---|---|
| D1 | Ambition | Hardened ontology **first**, then two KGs that use it. |
| D2 | Perceptual scope | Taste + chemesthesis + a receptor/transduction layer. No aroma, no cross-modal flavour. |
| D3 | Human perception data | **Published studies only.** No new tasting; the Matsuyama sheet was never collected. |
| D4 | The two KGs | KG1 Tastant KG (ChemTastesDB-based); KG2 Perception-evidence KG (hand-curated literature). Not a food KG: FooDB/FlavorDB2 redistribution rights are unresolved. |
| D5 | BitterDB | CC BY-NC-ND. Request permission from the Niv lab; until granted, cross-reference by ID only, copy no data. |
| D6 | Interaction rules | Become **classes** defined by restrictions; cited studies become **observation instances**. Removes the class/individual punning. |
| D7 | Tastant claims | Reified (`compound elicits quality`, with source, evidence type, optional concentration). Unit of KG1. |
| D8 | Evidence model | HTO evidence types mapped to ECO; PROV-O derivation on every claim; dcterms on sources. |

## 3. Ontology v2 — work items

Ordered by reviewer weight. The ROBOT-template pipeline, tests and competency
questions stay and are extended, not replaced.

### 3.1 Receptor and transduction layer (new template `src/templates/receptors.tsv`)

- All 25 human TAS2Rs, TAS1R1/TAS1R2/TAS1R3 and the two heterodimers (sweet
  TAS1R2+TAS1R3, umami TAS1R1+TAS1R3), OTOP1 (sour), ENaC subunits (salt, flagged
  contested in humans), CaSR (kokumi, candidate), CD36 and GPR120 (fat, candidate),
  TRPV1, TRPA1, TRPM8 (chemesthesis), CA4 (carbonation).
- Genes and proteins are **imported by identifier** (HGNC for genes, PR or UniProt
  for proteins), never redefined. HTO adds only the *taste receptor role* classes and
  the links quality → receptor via the existing `HTO:0000062 detected by receptor`.
- Each quality→receptor axiom carries a citation (reviewed abstract, verified PMID).
- Genotype model generalised: `HTO:0000015 TAS2R38 diplotype` gains a parent
  `taste receptor diplotype`; haplotypes PAV, AVI, AAV, PVI, AAI, PAI as individuals
  with the three rs IDs recorded; a pattern so TAS2R43/TAS2R31 deletions and
  TAS1R variants fit later without restructuring.

### 3.2 Interaction rules → classes; observations → instances

- `HTO:0000411`–`HTO:0000419` become subclasses of `HTO:0000410 taste interaction`
  with equivalence/subclass axioms of the form
  `interaction agent some sweetness and interaction target some bitterness and
  interaction effect value suppression`.
- A new class `taste interaction observation` (IAO information content entity)
  carries: the rule it instantiates (`rdf:type`), `demonstrated with` compounds,
  `interaction condition`, citation, evidence type, and PROV derivation.
- The nine existing citations become nine observation instances; the dropped
  candidates in findings §4.1 that were verified-but-out-of-model (metallic
  suppression by sucrose, PMID:38147162) are added once ferrous sulfate is
  imported.
- The 17 punned IRIs disappear. A test asserts zero class/individual punning.

### 3.3 Reified tastant claims

- New class `tastant taste claim` (ICE): `claim compound` (ChEBI or PubChem IRI),
  `claim quality` (HTO quality), `has evidence type`, `source statement`,
  `prov:wasDerivedFrom`, optional `at concentration` (value + unit, UO) and
  `claim taster group`.
- `HTO:0000085 elicited by tastant` remains as the curated, ontology-level shortcut
  for the handful of reference tastants; the KG uses claims.
- `food contains tastant` claims get the same treatment (closes findings §8.2).

### 3.4 Evidence model aligned to standards

- `HTO:0000241 literature` → `ECO:0000033 author statement supported by traceable
  reference`; `panel data` → `ECO:0000006 experimental evidence`; `expert assertion`
  → `ECO:0000205 curator inference`; `personal tasting` → `ECO:0000033`-adjacent
  with an HTO-specific subclass. Exact codes verified against ECO before use.
- Every claim/observation: `prov:wasDerivedFrom <source>`, `prov:wasAttributedTo`
  curator (ORCID), `dcterms:source` with PMID/DOI IRI.
- Profile entries (`HTO:0000400`) keep their shape; they gain the same PROV triples.

### 3.5 Lexicon completion, bounded

- Add only what KG1 and ISO 5492 require: `tasteless` modelled as an *absence
  claim* (claim quality = none, with `absent` level), not as a quality; multi-taste
  compounds = multiple claims; add `alkaline taste`, `soapy taste` only if ISO 5492
  lists them and ChemTastesDB classes need them (check first); chemesthetic
  additions: `warming`, `numbing` (distinct from tingling), `drying` (as astringency
  sub-descriptor) if sources justify.
- Candidate tastes stay under `HTO:0000120`. Nothing is promoted.
- Each added term: definition, source, and at least one mapping or axiom.

### 3.6 Modelling and QC fixes carried over

- Template restructure so per-annotation sources are expressible (findings §8.3).
- `qc_orphan.rq` strengthened to root reachability with the three allow-listed roots.
- `make report` kept at 0 violations; OOPS! and FOOPS! reports added under `docs/qa/`.

### 3.7 Publication hygiene

- Namespace moves to `https://w3id.org/hto/` with versioned IRIs
  (`https://w3id.org/hto/2026-12-01/hto.owl`); OBO-style `HTO_0000001` local names
  kept so a later OBO Foundry registration is a redirect, not a rename. w3id
  redirect PR filed.
- WIDOCO documentation in `docs/widoco/`, published via GitHub Pages.
- Zenodo deposit with DOI (ontology + both KGs), BioPortal upload, OBO Foundry
  new-ontology request issue, LOV submission.
- Schema diagram (SVG) of the four layers plus chain.
- `CITATION.cff`, `SUSTAINABILITY.md` (maintainer, release cadence, issue policy).

## 4. KG1 — Tastant KG (revised 2026-11-02)

Two files, split by licence so neither contaminates the other:

- **`kg/tastant-chemtastes.ttl` (CC BY 4.0).** Source: ChemTastesDB v2.1,
  Zenodo 10.5281/zenodo.15051366 (published 2025-03-19), 4075 compounds with
  name, PubChem CID (1692 rows have none), CAS, canonical SMILES, a free-text
  `Taste` descriptor (87 distinct tokens after normalisation) and a `Class taste`
  (Bitterness 1615, Sweetness 1313, Non-sweetness 304, Tastelessness 232,
  Umaminess 220, Multitaste 179, Miscellaneous 119, Sourness 49, Non-bitterness 28,
  Saltiness 16), plus 145 reference codes resolved to citation strings.
  Pipeline `scripts/kg/chemtastes2rdf.py`: the `Taste` descriptor (not the coarse
  class) is tokenised against a committed map `src/kg/chemtastes_descriptors.tsv`
  → one `HTO:0000430 tastant taste claim` per (compound, quality) for present
  qualities and one `HTO:0000432 tastant taste absence claim` for non-sweet /
  non-bitter / tasteless; chemesthetic descriptors (astringent, cooling, pungent,
  heating, tingling) map to HTO chemesthetic qualities instead of being dropped.
  An unmapped token fails the build. Each claim carries evidence type
  `HTO:0000245 database record` (→ ECO:0000311 imported information), the
  ChemTastesDB record as `source statement`, `prov:wasDerivedFrom` the Zenodo DOI
  and every reference DOI resolved through Crossref (`src/kg/chemtastes_references.tsv`),
  and `prov:wasAttributedTo` the ChemTastesDB agent. HTO did not re-read the
  primary sources; the evidence type says so.
- **`kg/tastant-receptors.ttl` (CC BY-SA 4.0).** Compound → receptor-gene claims
  from two open sources: IUPHAR/BPS Guide to PHARMACOLOGY 2026.3.1 (`interactions.csv`,
  ODbL + CC BY-SA 4.0; 296 human rows on HTO's 39 genes, 235 ligands all with
  PubChem CIDs, 268 rows with PMIDs) and ChEMBL 37 (CC BY-SA 3.0, upgradeable to
  4.0; 27 human taste-receptor targets, EC50/IC50 rows with a pChEMBL value).
  Classes: `HTO:0000433 receptor ligand claim` with subclasses `HTO:0000434 receptor
  activation claim` (agonist, activator; EC50) and `HTO:0000435 receptor inhibition
  claim` (antagonist, channel blocker, inhibitor; IC50); properties `claim receptor`,
  `ligand action`, `potency value`, `potency type`. BitterDB (CC BY-NC-ND) is not
  used; permission is still worth asking for a later release.
- **Identifier resolution:** PubChem CID → UniChem (ChEBI, ChEMBL, GtoPdb, InChIKey);
  rows without a CID go SMILES → PubChem PUG REST → CID first. The whole mapping is
  a committed cache (`src/kg/compound_ids.tsv`) so the build is offline-reproducible;
  compounds resolve to `obo:CHEBI_n` when ChEBI knows them, else to
  `https://identifiers.org/pubchem.compound:CID`, else to a `https://w3id.org/hto/data/compound/chemtastes/ID`
  node carrying the SMILES.
- **Showcase question (cq17):** which compounds activate TAS2R38, which quality that
  receptor detects, and which TAS2R38 diplotype groups therefore perceive them
  differently. Answering it needs one ontology axiom added here: `HTO:0000015
  TAS2R38 diplotype ⊑ diplotype of gene some HGNC:9584`.
- **Validation:** SHACL shapes for every claim class (`shapes/claims.shacl.ttl`),
  run by `scripts/shacl_check.py` in `make validate` over all instance graphs.
- **Outputs:** the two Turtle files, `kg/void.ttl` (VoID + licences + source versions),
  `kg/README.md`, KG rows in `docs/qa/metrics.md`, gap report
  `docs/kg/chemtastes-gaps.md`. Zenodo DOI in plan 4.

## 5. KG2 — Perception-evidence KG (revised 2026-11-11)

- **Scope:** 24 published human studies, each value traceable to a table or a
  passage of the text. Values are never read off figures. Three families:
  1. TAS2R38 × PROP/PTC thresholds and intensities by diplotype — 9 papers found
     by search. The papers first named here do not qualify: Aoki 2023 and Bufe
     2005 give per-diplotype values in figures only; Kim 2003 and Hayes 2008 have
     no open full text.
  2. Binary mixture interactions — 4 papers that tabulate ratings alone and in
     mixture, covering 8 of the 12 rules. Five of the existing observations' own
     sources are paywalled or figure-only and contribute no numbers.
  3. PROP taster-status distributions (5 papers) and basic-taste thresholds by
     population (6 papers).
- **Model:** a published group result is a claim: `group result claim` ⊑ `taste
  claim`, with subclasses for thresholds, intensity ratings and taster-status
  distributions, reported for a `taster group` in a `tasting session` (the study),
  with statistic, value, dispersion, unit and a source locator — all with ECO +
  PROV, evidence type `literature`. The single-taster datum classes stay for
  tasting-sheet data.
- **Curation sheet** `data/raw/published/pmid<id>.csv` (one per paper, one row per
  printed number) plus `studies.tsv` → `scripts/kg/published2rdf.py` (replaces the
  v1 script). `make verify-citations` must pass before a sheet is merged.
- **Checking:** each row carries the cell as printed; `scripts/kg/check_published.py`
  confirms it occurs in the fetched full text and stamps the row. Rows from sources
  that cannot be fetched mechanically wait for a human stamp. Unstamped rows are
  left out of the graph and listed in `docs/kg/perception-gaps.md`.
- **Outputs:** `kg/perception.ttl` (CC BY 4.0), VoID, gap report, Zenodo DOI in plan 4.

## 6. Evaluation

1. **Competency questions** — the 14 existing plus new ones on real data, including
   the chain question: *which compounds/foods should taste different to PAV/PAV vs
   AVI/AVI carriers, on what evidence?* Each CQ has an expected-shape test.
2. **Structural quality** — OOPS! pitfalls (fixed, report kept), FOOPS! FAIR score,
   ROBOT report, ELK reasoning time, metrics table (classes, properties, axioms,
   individuals, imports).
3. **Comparison table** — W3C wine ontology, Organoleptic and Sensory Ontology
   (Naravane & Lange 2017), FoodOn, PATO, NCIT, ChemTastesDB, BitterDB, FlavorDB2:
   coverage of qualities / events / receptors / genotype / evidence / open licence.
4. **Expert review** — 2–3 sensory or taste-genetics scientists check a sample of
   claims and the lexicon; candidates to be named by Chang.
5. **Data validation** — SHACL shapes over every instance graph, run in `make validate`
   and reported in the paper (added 2026-11-02).
6. **Literature coverage** — HTO qualities scored against taste descriptors extracted
   from ~30 recent sensory papers (plan 4; added 2026-11-02).

## 7. Paper (15 pages, LNCS)

1 Introduction and the gap · 2 Related resources · 3 Requirements and competency
questions · 4 Ontology design (schema diagram) · 5 Evidence model · 6 The two KGs
and how they were built · 7 Evaluation · 8 Availability, sustainability, limitations.

Resource links block after the abstract: type, licence (CC BY 4.0 / MIT), DOI, URL.

## 8. Timeline (9 weeks to 17 Dec 2026)

| Weeks | Work |
|---|---|
| 1–3 | Ontology v2 items 3.1–3.6, pipeline, tests green |
| 3–5 | KG1 build; KG2 curation in parallel |
| 5–7 | Publication hygiene (3.7), evaluation, expert review sent out |
| 7–9 | Paper, figures, rebuttal-proofing; abstract by 10 Dec |

## 9. Out of scope

Aroma/olfaction; a food KG from FooDB/FlavorDB2 (licence); a new tasting; numeric
interaction magnitudes as portable values; non-human taste; BFO re-grounding beyond
what OBI/IAO parents already give.

## 10. Risks

- **R1 BitterDB permission refused** → KG1 receptor links are thinner; stated plainly.
- **R2 KG2 curation time** → cap at 15 papers; quality over count.
- **R3 w3id/Zenodo/BioPortal latency** → file early (week 5), not at the end.
- **R4 Expert reviewers unavailable** → fall back to a documented self-audit against
  ISO 5492 and a published sensory lexicon; say so.
- **R5 ESWC 2027 Resources track changes rules** (anonymity, page limit) → re-check
  the CfP when published; the paper is written to the 2026 criteria until then.
- **R6 ChemTastesDB licence text is self-contradictory** (added 2026-11-02): the Zenodo
  record and the readme heading say CC BY 4.0, but the readme then lists NonCommercial
  and NoDerivatives clauses. Ship under CC BY 4.0 as the Zenodo metadata states, cite
  Rojas et al. 2022 and the DOI, and email the maintainer (Cristian Rojas) to confirm;
  the ChemTastesDB-derived file is kept separate so it can be withdrawn without
  touching the receptor file.
- **R8 Few papers tabulate** (added 2026-11-11): of about 400 full texts examined,
  24 give group-level numbers in a table or in the text, and several of those are
  selected samples, patient groups or transformed values. KG2 is therefore small
  (about 190 rows) and says so; 7 papers need a human check because their full
  text cannot be fetched mechanically.
- **R7 Resolver rate limits** (added 2026-11-02): ~2400 UniChem calls, ~1700 PubChem
  SMILES lookups and 145 Crossref queries. All results are committed caches; the
  build never needs the network. Resolvers sleep between calls and resume from cache.
