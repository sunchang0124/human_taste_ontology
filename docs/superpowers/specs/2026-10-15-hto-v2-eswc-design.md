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

## 4. KG1 — Tastant KG

- **Source:** ChemTastesDB March-2025 release, Zenodo 10.5281/zenodo.15051366,
  CC BY 4.0, 4075 compounds: name, PubChem CID, CAS, SMILES, taste class
  (sweet 1313, bitter 1615, umami 220, sour 49, salty 16, multitaste 179,
  tasteless 232, non-sweet 304, non-bitter 28, miscellaneous 119), reference.
- **Pipeline** `scripts/kg/chemtastes2rdf.py`: XLSX → one `tastant taste claim`
  per (compound, class); class→HTO quality map in `src/kg/chemtastes_classes.tsv`
  (multitaste expands using the per-compound notes where present, else a single
  `multitaste` claim flagged for curation; non-sweet/non-bitter become absence
  claims; miscellaneous excluded and counted).
- **Identifier resolution:** PubChem CID → ChEBI via UniChem (cached, offline-
  reproducible from a committed mapping file); unresolved stay PubChem IRIs.
- **Receptors:** TAS2R–ligand pairs from open sources only (GtoPdb pages where
  downloadable; the papers behind HTO's own receptor axioms). BitterDB: by-ID
  cross-reference until permission is granted.
- **Outputs:** `kg/tastant.ttl`, VoID description, counts table, Zenodo DOI.

## 5. KG2 — Perception-evidence KG

- **Scope:** 15–25 published human studies, each value traceable to a table or
  figure. Three families:
  1. TAS2R38 × PROP/PTC thresholds and intensities (Aoki 2023 with numbers read from
     the PDF; Bufe 2005; Kim 2003; Hayes 2008; others found by search).
  2. Binary mixture interactions — the nine existing rules' source tables, plus
     the verified-but-dropped candidates in findings §4.1.
  3. PROP taster-status distributions and basic-taste thresholds by population.
- **Model:** HTO percept core — `tasting session` (the study), `taster group` as
  participant, `detection/recognition threshold datum`, `intensity rating` on the
  named scale, `taste interaction observation` — all with ECO + PROV.
- **Curation sheet** `data/raw/published/*.csv` (one per paper) → `scripts/kg/published2rdf.py`
  (generalises the v1 script). `make verify-citations` must pass before a sheet is
  merged.
- **Outputs:** `kg/perception.ttl`, VoID, Zenodo DOI.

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
