# TasteO — Human Taste Ontology

No ontology dedicated to human taste perception was found on 2026-09-17 in the
OBO Foundry registry (267 ontologies) or the EBI Ontology Lookup Service
(`docs/evaluation/comparison.md` compares the twelve nearest resources), and TasteO fills that gap by making a single person's
single perception of a single tasted sample a first-class, addressable,
FAIR thing.

## The gap

| Concept | Exists today? | Where |
|---|---|---|
| bitter (as a quality of a physical entity) | yes | `PATO:0002474`; a related match to TasteO bitterness, which is a quality of the taster's experience |
| sweet, sour, salty, umami (as qualities) | **no** | only `NCIT`, a cancer thesaurus, not OBO-style |
| astringency (as a perceptual quality) | **no** | `CHEBI:74783` exists but is a *chemical role*, a category error |
| kokumi, oleogustus, mouthfeel | **no** | nowhere in OLS |
| aftertaste | **no** | only `SNOMED:110365009` |
| a tasting event (who tasted what, perceived what) | **no** | not in OBO or OLS; PO2/TransformON models a sensory evaluation step, without receptor or genotype |

FoodOn covers foods, FOBI covers food biomarkers, CDNO covers nutrition
composition, and FIDEO covers food–drug interactions — none of them cover what
a person perceives when they taste something. TasteO fills exactly the gaps
above and reuses everything else it can find. See `docs/findings.md` for the
full prior-art search.

**Version 2 (developed from October 2026, released as 2.0.0 in December 2026)** adds a receptor and genotype layer, turns the
interaction rules into classes backed by cited observations, reifies every
claim with its evidence, and declares class/individual punning in the ontology for taste
descriptors only (the graphs also use gene, compound, unit, taster-status and rule classes as values). The decisions
taken while building it are in `docs/findings.md` §9.

## One example, end to end

Setoka is a tangor grown in Ehime. Here is what TasteO can say about a glass of
its juice, and what it can work out for itself.

**The mechanism.** Setoka is a complex citrus hybrid, and complex citrus
hybrids develop limonoid bitterness in stored juice. That chain is three
statements, each a separate, queryable fact:

```
setoka juice  --contains tastant-->     limonin (CHEBI:16226)
limonin       --elicits-->              limonoid bitterness (TASTEO:0000132)
limonoid bitterness --is a-->           bitterness (TASTEO:0000114)
bitterness    --perceived via-->        bitter perception (GO:0050913)
```

**The ontology then tells you what to go and taste.** Nobody has recorded what
setoka juice actually tastes like, but TasteO knows it contains a compound that
elicits a quality no one has annotated on it. Competency question `cq13` says
so, unprompted:

```
$ make validate
setoka juice      | limonoid bitterness | limonin
iyokan juice      | limonoid bitterness | limonin
grapefruit juice  | flavanone bitterness | naringin
PROP test strip   | thiourea bitterness  | 6-propyl-2-thiouracil
```

**Recording the answer takes one line.** Add this to a copy of
`data/profile_sheet.csv` and run the converter — the blank `phase` column would
mean *overall*, so naming `finish` is what says the bitterness arrives late,
after the glass has been poured:

```csv
food_id,food_label,quality,level,phase,taster_group,source_type,source,explained_by
,setoka juice,bitterness,slight,finish,,personal tasting,your name 2026-09-18,
```

**And it can differ by who is tasting.** Adding a `taster_group` turns one
claim into a claim about a population: `TAS2R38 PAV/PAV` and `TAS2R38 AVI/AVI`
can carry different levels for the same juice, the same quality and the same
phase — which is the thing a spreadsheet column called `bitter_1_9` cannot say.

Two notes on the design. FoodOn has no term for setoka juice, so it carries a local
identifier and appears in `docs/needs-foodon.md` as a candidate for a new-term
request — as does iyokan. And "setoka juice contains limonin" is recorded as an
`expert assertion`, not as `literature`: limonoid bitterness in complex citrus
hybrids is well documented, but nobody has measured limonin in setoka juice
specifically, and the sheet has a column that makes the difference visible.

## Quick start

**Prerequisites:** Java 21 (ROBOT 1.9.10 is built for it) and Python 3.9 or
newer with the packages in `requirements.txt` (`pip install -r
requirements.txt`; rdflib 7 and pytest 7 or newer).

```bash
bash scripts/setup.sh   # downloads the pinned ROBOT 1.9.10 jar
make build               # templates -> reasoned tasteo.owl, tasteo.obo, tasteo.json
make test                 # report (QC) + validate (competency questions) + pytest
make release-check        # test + OWL 2 DL profile and HermiT on ontology and tasting example
make validate             # build the instance data, run the twenty-six competency questions and the SHACL shapes
make kg                   # rebuild the knowledge graphs (kg/tastant-*.ttl, kg/perception.ttl) offline from committed files
make publish              # build, then write ontologies/tasteo/tasteo.ttl: committing it on main makes a release
```

`make build && make validate` and `make test` both currently succeed with zero
failures (see `docs/findings.md` for the exact competency-question output,
`docs/pato-gap-report.md` for the gap table and `docs/qa/metrics.md` for the
generated release metrics). `source scripts/env.sh` first if `java` is not on
your PATH.

## What TasteO reuses

TasteO never redefines a term it can import. The authoritative list of every
external term reused, with the source and why it was pulled in, is
`src/external_terms.tsv` — currently 111 terms: HGNC (39), CHEBI (18), GO (11), FOODON (8), PATO (6), OBA (6), UBERON (4), HP (4), ECO (4), OBI (3), IAO (3), UO (3), CL (1), SO (1).
OBO terms are imported as a small MIREOT-style module under `src/imports/`,
built by `scripts/build_imports.py` from the OLS4 API; the 39 human receptor
genes are imported from the HGNC REST API as `https://identifiers.org/hgnc/<id>`
IRIs (see "Design decisions" for why genes rather than proteins).

Being imported is not the same as being used. The receptor genes, the ECO
evidence terms and the UO units are all referenced by v2 axioms, mappings or
converters; the anatomy, cell and phenotype terms (UBERON, CL, HP) remain
declared for the bridge layer and are not yet referenced by any TasteO axiom.

## Five-layer structure

SULO 0.2.14 supplies the upper ontology. TasteO retains domain classes from
sources including OBI, IAO and SO where they describe the same entity.
`make metrics` regenerates the [release counts](docs/qa/metrics.md).

- **Layer 0 — Receptors and genotype** (`src/templates/receptors.tsv`,
  `src/templates/receptor_axioms.tsv`, and the haplotype rows of
  `src/templates/core.tsv`). Seven grouping classes under `TASTEO:0000500 taste
  receptor gene` (itself under `SO:0000704 gene`), the 25 functional human
  TAS2Rs, TAS1R1/2/3, OTOP1, the three ENaC subunits, CASR, CD36, FFAR4,
  TRPV1, TRPA1, TRPM8 and CA4 parented under them, and fourteen
  `detected by receptor` axioms on qualities, each annotated with the PMID
  whose abstract was read for it (`cq15` lists them). The TAS2R38 model is
  generalised: `TASTEO:0000027 taste receptor diplotype` is the parent of
  `TASTEO:0000015 TAS2R38 diplotype`, the five haplotypes of PMID:12595690 (PAV, AVI,
  AAV, PVI, AAI) and the three common diplotypes are named individuals, and genotype
  taster groups point at those individuals.
- **Layer 1 — Percept core** (`src/templates/core.tsv`). Tasting and reporting
  are ordered processes within the same session. SULO's PRO pattern represents
  the taster and stimulus roles in the tasting event. Percept and liking reports
  participate in the reporting event. Each scalar rating links to its scale and
  carries a value through `sulo:hasValue`.
- **Layer 2 — Quality lexicon** (`src/templates/qualities.tsv`, 37 classes).
  Rooted at `TASTEO:0000100 perceptual taste quality`. Basic tastes, candidate
  tastes (now including `alkaline taste`), bitterness subtypes, chemesthetic
  qualities flagged as trigeminal (now including `warming sensation` and
  `numbing sensation`), temporal qualities, hedonic qualities. Every
  editorial `rdfs:comment` carries its own axiom-level `IAO:0000119` source.
- **Layer 3 — Bridges** (`mappings/*.sssom.tsv`, six files). SSSOM mappings
  from TasteO terms to NCIT, GO, ChEBI, OBA, PATO and, new in v2, ECO for the
  evidence types, each with `mapping_justification` and a
  predicate chosen per mapping.
- **Layer 4 — Claims, interactions and taster groups**
  (`src/templates/profiles.tsv`, `src/templates/interactions.tsv`). Every
  reified statement is a `TASTEO:0000440 taste claim`: a food's profile entry,
  a tastant taste claim, a food composition claim, or an interaction
  observation. See "Taste profiles" and "Claims and evidence" below.

## The tasting sheet

`data/tasting_sheet.csv` is the blank collection template; `scripts/sheet2rdf.py`
converts a filled sheet to validated RDF instance data. The consent and safety
text now lives at the head of `data/tasting_sheet.csv` itself, as `#` comment
lines that the converter skips, so it travels with the sheet handed to
participants instead of only with this README. It is adapted from the design
spec §8 (which states the requirement in prose rather than giving fixed
wording), and reads:

> You are identified only by an anonymous code you choose yourself. No names
> and no identifiers that could re-identify anyone are collected. Taking part
> is voluntary: you may decline, or stop at any point, with no consequence.
> This is a food-preference exercise using commercially available juices and
> taste strips, not a clinical investigation. Anyone with a citrus allergy, or
> a sensitivity to the taste strips, should not take part.

The sheet has a `consent` column, and `sheet2rdf.py` refuses to emit any row
for a participant unless that column reads `yes`: `data/raw/example_tasting.csv`
includes one participant (`P99`) who declined consent precisely to exercise
this gate, and no assertions are produced for them.

The tasting converter gives each tasting event one reporting event. Percept
reports refer to the oral sensory experience and a lexicon descriptor. The
liking report refers to the tasting and contains its hedonic rating. A reported
PROP status is a datum about the taster in that session. An explicit yes or no
aftertaste answer is a boolean datum about the finish phase. A zero intensity
is a recorded response. The competency queries also read the older RDF exports.

`make release-check` runs the offline checks and classifies both `tasteo.owl`
and its union with the rebuilt tasting example using HermiT after an OWL 2 DL
profile check. The claim KGs are validated and queried as RDF using SHACL and
SPARQL. See [the schema](docs/schema.md#one-tasting) for the tasting pattern.

## Taste profiles

Everything above this section is about a **percept**: one tasting event, one
taster, one moment. A **taste profile entry** is a different kind of claim: it
says that a *kind* of food or drink — satsuma juice in general, not the glass
someone drank on 18 September — carries a quality at some level, without
needing a taster to have been in the room. You use a profile entry when you
want to say "iyokan juice is slightly bitter in the finish" as a fact about
iyokan juice, the way a tasting note or a spec sheet would, rather than as a
report of what one person perceived on one occasion.

**The profile sheet**, `data/profile_sheet.csv` (seeded example at
`data/raw/example_profiles.csv`), has one row per claim:

| Column | Required | Content |
|---|---|---|
| `food_id` | no | A FoodOn CURIE, e.g. `FOODON:03301710`. Left blank, the food gets a local identifier instead and is listed in the FoodOn gap report (below). |
| `food_label` | yes | The name people would actually use, e.g. `iyokan juice`. |
| `quality` | yes | An TasteO taste quality, by label or CURIE, e.g. `bitterness`. |
| `level` | yes | One of five ordinal levels: `absent`, `slight`, `moderate`, `strong`, `intense`. |
| `phase` | no | One of `attack`, `mid-palate`, `finish`, `overall`. **Blank means `overall`** — the whole tasting taken together, not any one stage of it. |
| `taster_group` | no | A named taster group (see below). **Blank means `general population`** — no genotype or phenotype qualifier. |
| `source_type` | yes | Where the claim comes from: `literature`, `panel data`, `expert assertion`, or `personal tasting`. |
| `source` | yes | Free text, or a `PMID:…`/`doi:…` when `source_type` is `literature`. |
| `explained_by` | no | An interaction rule CURIE (see below) that accounts for the level reported. |

The two blank-means-something-specific defaults are the ones easy to miss when
filling the sheet by hand: an entry with no `phase` is not "unspecified," it
is asserted to hold across the whole tasting, and an entry with no
`taster_group` is asserted to hold for tasters generally, not just for
whoever happened to write the row.

**Recording a group-specific claim.** Not every claim holds for everyone. To
say something is true only for people with a particular genotype or measured
phenotype, fill `taster_group` with a seeded group instead of leaving it
blank — for example `TAS2R38 PAV/PAV taster group`, `TAS2R38 AVI/AVI taster
group`, `PROP non-taster group`, `PROP medium-taster group`, or `PROP
super-taster group`. The seed data does exactly this for PROP bitterness: the
same quality, at three different levels, filed as three rows that differ only
in `taster_group`. A `personal tasting` row from one named source is a
first-class claim too — it has to say so in its `source_type`.

**Interactions.** Some qualities change how strongly another quality reads —
sweetness commonly suppresses bitterness, for instance. TasteO ships twelve such
rules as **classes** under `TASTEO:0000410 taste interaction observation`, via
`TASTEO:0000420 suppression interaction` or `TASTEO:0000421 enhancement
interaction`, each defined by existential restrictions naming its agent and
target quality, always with a direction (never "sweet and bitter interact,"
always "sweetness suppresses bitterness"). The evidence is kept apart from
the rule: `src/interactions/observations.tsv` holds one row per cited study,
naming the compounds actually tested, the conditions the abstract reports,
and the PMID; `scripts/interactions2rdf.py` turns those rows into instance
data (`data/rdf/interactions.ttl`) typed by the rule they instantiate, with
PROV-O derivation to the paper. One rule can therefore carry many papers,
and a paper that tests several pairs becomes several observations. A profile
entry can point at a rule through `explained_by`, and the converter checks
that the rule's target is the row's quality. The full table, generated from
both files, is `docs/interactions.md`.

**What a food contains**, as opposed to what it tastes like, is recorded
separately, in a sheet of its own: `data/food_tastants.csv` is the blank
template (`food_id, food_label, tastant, source_type, source`, with the same
`#` comment header as the profile sheet), and `data/raw/example_food_tastants.csv`
is the seeded example. This is a fact about the food's chemistry, not one more
line of its taste profile. Its `source_type` and `source` columns are held to
exactly the rule the profile sheet's are: one of the four evidence types, a
non-empty source, and a `PMID:`/`doi:` rather than free text whenever
`source_type` is `literature`.

**The FoodOn gap report.** Many real foods — iyokan is the case that started
this project — have no FoodOn term. Rather than force a profile entry onto
the wrong FoodOn class, a blank `food_id` gets a local IRI and is listed in
the generated `docs/needs-foodon.md`, which feeds the upstream new-term
requests in `docs/term-requests/`.

**Building the seed data:** `make profiles` runs `scripts/profile2rdf.py` over
the two *example* sheets — `data/raw/example_profiles.csv` and
`data/raw/example_food_tastants.csv` — writing `data/rdf/profiles.ttl` and
regenerating the committed `docs/needs-foodon.md`. It is also run as part of
`make validate`.

**Converting your own sheet is a direct call, not `make profiles`.** That
target's inputs are hardcoded to the examples, so running it after filling in
`data/profile_sheet.csv` would convert the example data and hand you a graph
full of satsuma juice. Call the script with your own paths instead:

```bash
python3 scripts/profile2rdf.py data/profile_sheet.csv my-profiles.ttl \
    --tastants data/food_tastants.csv \
    --gap-report my-needs-foodon.md
```

`--tastants` and `--gap-report` are both optional. The gap report defaults to
`needs-foodon.md` **beside the output `.ttl`**, never inside `docs/`, so
converting a sheet of your own cannot overwrite the repository's committed
report.

Every validation failure is a rejection naming the physical line in your file,
and a sheet with even one bad row produces no graph at all — partial output
would be worse than none.

**Two things this layer does not give you, said plainly rather than left for
you to discover:**

- **Named individuals — the slot vocabularies (levels, phases, taster
  groups, evidence types) and the haplotype and diplotype individuals — do
  not reach the OBO release.** `tasteo.obo` contains zero `[Instance]` stanzas;
  this is how ROBOT's OBO conversion treats named individuals in general.
  The interaction rules are no longer affected, because in v2 they are
  classes. Use `tasteo.owl` or `tasteo.json` for the vocabularies.
- **A profile entry is a claim, not a measurement**, and levels are not
  comparable across sources — one person's *strong* is another's *moderate*,
  and a `personal tasting` level is not commensurate with a `literature`
  level from a different study. A profile row does not require any tasters
  at all, so this layer is not evidence about what any population perceives.
  See `docs/findings.md` for the full statement of this limitation.

## Claims and evidence

Everything TasteO asserts about taste that is not a definition is a **claim**,
and every claim says where it comes from. `TASTEO:0000440 taste claim` (an IAO
information content entity) has these subclasses: `TASTEO:0000400 taste profile
entry` (a food carries a quality at a level), `TASTEO:0000430 tastant taste
claim` (a compound elicits a quality, optionally at a concentration and for a
taster group), `TASTEO:0000432 tastant taste absence claim` (a compound was found
not to elicit a quality), `TASTEO:0000431 food composition claim` (a food contains a
compound), `TASTEO:0000410 taste interaction observation` (one cited
observation that one quality altered another), and `TASTEO:0000433 receptor
ligand claim` with its subclasses `receptor activation claim` and `receptor
inhibition claim` (a compound acts on the product of a receptor gene, with the
source's action word and potency). All of them carry `TASTEO:0000094 has evidence type`
(one of `literature`, `panel data`, `expert assertion`, `personal tasting`,
`database record`, mapped to ECO in `mappings/tasteo-eco.sssom.tsv`), `TASTEO:0000093 source
statement`, and — whenever the source is a PMID or DOI —
`prov:wasDerivedFrom` and `dcterms:source` pointing at the resolvable IRI,
plus `prov:wasAttributedTo` the curator in `src/curators.tsv`. The helper
that writes this is one function, `add_provenance` in
`scripts/hto_common.py`, so no converter can forget a piece of it.

Every PMID in the templates, the observations and the data sheets is
resolved by `make verify-citations`, and `--record` writes the resolved set
to `docs/verified-citations.tsv`; a test refuses any receptor axiom whose
citation is not in that file. Resolution is necessary, not sufficient: the
abstract of every citation was read before the row that cites it was
written, and `docs/findings.md` §4 records what each supports.

## Knowledge graphs

TasteO ships with the **Tastant KG**, two Turtle files under `kg/` that
instantiate the claim classes with published database content:

- `kg/tastant-chemtastes.ttl` (CC BY 4.0): one `tastant taste claim` or
  `tastant taste absence claim` per compound and quality in ChemTastesDB v2.1
  (Zenodo 10.5281/zenodo.15051366), read from its free-text taste descriptor
  through a committed descriptor map, with compounds resolved to ChEBI or
  PubChem identifiers.
- `kg/tastant-receptors.ttl` (CC BY-SA 4.0): one `receptor activation claim`
  or `receptor inhibition claim` per ligand–receptor row of the IUPHAR/BPS
  Guide to PHARMACOLOGY and per EC50/IC50 potency row of ChEMBL on the human
  taste receptors, each pointing at the gene IRI the ontology already imports.

Every KG claim carries the evidence type `TASTEO:0000245 database record`
(ECO:0000311 imported information): TasteO re-states what the source database
says and did not re-read its primary papers, but `prov:wasDerivedFrom` links
the Zenodo record, the Crossref-matched reference DOIs, the PubMed ids and the
source record pages so a reader can. The files are separate because their
licences differ. `make kg` rebuilds both offline from committed caches; the
network steps (PubChem, UniChem, Crossref, ChEMBL) write those caches and are
documented in `kg/README.md`, together with the question
`queries/cq17.rq` (the paper's lead query is `queries/cq21.rq`): which compounds activate TAS2R38, which quality that
receptor detects, and which TAS2R38 diplotype groups therefore perceive them
differently. SHACL shapes for every claim class (`shapes/claims.shacl.ttl`)
run in `make validate`.

The **Perception-evidence KG**, `kg/perception.ttl` (CC BY 4.0), holds what
published human studies report for groups of tasters: taste thresholds,
intensity ratings (alone and in mixtures) and counts of PROP taster statuses,
from 17 papers (24 were curated; the values of the other seven await a check). Each value is a `group result claim` with the evidence type
`TASTEO:0000241 literature`, recorded exactly as printed, with its statistic,
unit, group, study and the table or passage it was read from. One rule
decides what enters the graph: a row of a curation sheet
(`data/raw/published/pmid<id>.csv`) becomes a claim only after a check
against the paper is recorded on it. `make verify-published` fetches each
open-access full text and stamps the rows whose printed cell it finds there;
rows from papers it cannot fetch wait for a person's stamp and are listed in
`docs/kg/perception-gaps.md` until then. `queries/cq21.rq` joins the two
graphs: for the compounds a database records as activating TAS2R38, the
results published for groups defined by a TAS2R38 diplotype.

**Tasting records of individual people**, `kg/tasting-*.ttl`, are conversions
of two open datasets, made to exercise the tasting-event model on data the
project did not collect:

- `kg/tasting-yeomans2022.ttl` (CC BY 4.0): 236 adults each rated the
  intensity of three sodium chloride and three PROP solutions on the gLMS;
  1,416 tasting events, with one of the file's two PROP taster status classifications (from cut-offs on the gLMS rating).
  Source: Yeomans, Vi, Mohammed and Armitage, University of Sussex,
  [doi:10.25377/sussex.14822634.v1](https://doi.org/10.25377/sussex.14822634.v1);
  paper [doi:10.1016/j.physbeh.2022.113702](https://doi.org/10.1016/j.physbeh.2022.113702).
- `kg/tasting-mennella2014.ttl` (CC0 1.0): for 118 mothers and 153 children,
  the lowest of three PROP concentrations reported as bitter and the genotype
  at TAS2R38 position 49 (rs713598). Source: Mennella, Reed, Roberts, Mathew
  and Mansfield, Monell Chemical Senses Center,
  [doi:10.5061/dryad.1jb04](https://doi.org/10.5061/dryad.1jb04);
  paper [doi:10.1371/journal.pone.0103107](https://doi.org/10.1371/journal.pone.0103107).

Only what the tasting model needs is converted: age, sex, BMI, questionnaire
scores, schooling and sibling grouping are left out, and the participant
numbers in the Monell graph are assigned by the converter. The source files
are not in this repository. `data/raw/tasting/SOURCES.tsv` records where each
was retrieved and its SHA-256; put the files in `tmp/tasting/` and run
`make tasting`, which refuses a file whose hash differs. `queries/cq25.rq`
returns mean PROP intensity by recorded taster status, and `queries/cq26.rq`
counts people by genotype and threshold for a compound that a database
records as activating the receptor.

## Changes since v1

- Obsoleted, never deleted: `TASTEO:0000230`–`TASTEO:0000232` (the effect
  vocabulary, replaced by the classes `TASTEO:0000420`/`TASTEO:0000421`) and
  `TASTEO:0000089 interaction effect` (the effect is now the rule's parent).
- `TASTEO:0000096 group defined by status` is an annotation property (it was an
  object property), so phenotype taster groups can name a status class
  without punning it. `TASTEO:0000097` now points at diplotype individuals.
- `TASTEO:0000082`, `TASTEO:0000093` and `TASTEO:0000094` have domain `TASTEO:0000440`.
- The seed profile rows for the PROP strip now name `thiourea bitterness`.
- `queries/qc_punning.rq` limits class/individual punning to the descriptors
  generated from the active quality lexicon. `queries/qc_orphan.rq` checks
  reachability from SULO for every active TasteO class.

## Design decisions and deviations

- **SULO and PATO.** TasteO sensory qualities belong to oral experiences.
  The mapping from TasteO bitterness to PATO bitter uses `skos:relatedMatch`
  to reflect their different bearers. Reference chemical stimuli are
  annotations on the lexicon class and support candidate retrieval in CQ13.
  Individual food and compound claims carry their own evidence.
- **Offline reasoning.** The build merges the pinned SULO axioms into
  `tasteo.owl` and classifies with HermiT. The OBO export keeps one comment
  per SULO entity where upstream has multiple comments.
- **Imports built from the OLS4 API rather than `robot extract`.** The
  source ontologies (ChEBI, FoodOn, GO, ...) exceed a gigabyte on disk and
  TasteO needs only 72 terms out of them; `scripts/build_imports.py` resolves
  each identifier live via OLS4 and writes a minimal module instead of
  running a MIREOT/SLME extraction over multi-gigabyte source files.
- **No DOSDP tooling dependency.** The bitterness-subtype pattern
  (`TASTEO:0000130`–`TASTEO:0000135` in `src/templates/qualities.tsv`) is
  DOSDP-*shaped* — one row per subtype, sharing a common structure — but is
  expressed inline as ordinary ROBOT template rows rather than run through
  DOSDP tooling, so the pipeline has one fewer moving part.
- **Chemesthesis is included but flagged.** Astringency, pungency, cooling,
  tingling and carbonation bite are marked explicitly as trigeminal, not
  gustatory (`TASTEO:0000140 chemesthetic quality`, not a subclass of basic
  taste quality) — excluding them would make the ontology useless for real
  sensory panels, but asserting they are taste would be wrong.
- **Candidate tastes are kept under a separate parent.** Fattiness
  (oleogustus), kokumi, metallic, calcium taste and starchy taste sit under
  `TASTEO:0000120 candidate taste quality`, a separate parent class from
  `TASTEO:0000110 basic taste quality`, so using TasteO does not commit you to
  treating them as basic tastes. The controversy is recorded in each
  definition instead: the ontology does not assert a scientific consensus
  that does not exist.
- **A common `rating` superclass was added.** `TASTEO:0000026 rating` was
  introduced above intensity rating and hedonic rating so that the data
  property `rating value` (`TASTEO:0000070`) has one domain that legitimately
  covers both, instead of being declared twice or given a domain wider than
  it should have.
- **Taste descriptors.** In OWL a lexicon IRI can be a quality class and a
  descriptor individual. The independent individual typing lets a report name
  the descriptor even for a zero score. The OBO export keeps the quality term.
  OBO Graphs JSON records the descriptor type edge on the class node. Use OWL
  when both declarations are needed.
- **Receptors are HGNC genes, imported by identifier.** OLS resolves the Protein
  Ontology's "TAS2R38 (human)" entry to an HGNC gene IRI, and the receptor
  databases (Guide to PHARMACOLOGY, ChEMBL, BitterDB) key on gene symbols. TasteO asserts membership of its grouping classes on those IRIs
  and never redefines them.
- **Bitterness is detected by the TAS2R family, not by 25 listed genes.**
  Which TAS2R detects which compound is a fact about the compound; it belongs
  in the tastant knowledge graph as a claim, not on the quality.
- **Haplotypes record rs IDs, not allele letters.** TAS2R38 is on the minus
  strand; rather than risk a strand-flipped allele, each haplotype's
  definition states the amino acid states and `defined by variant` lists
  the three rs IDs.
- **`TASTEO:0000065 has diplotype` and `TASTEO:0000066 threshold for quality`
  were added** during the published re-annotation work because the existing
  properties' declared domains and ranges did not fit the triples that
  re-annotation needed to assert; adding narrow, correctly scoped properties
  was judged better than forcing a triple through a property whose domain
  or range it would contradict.

## Publishing

TasteO is published by [OntoStart](https://github.com/micheldumontier/ontostart)
(`ontostart.yaml`, `.github/workflows/`):

- **Releases.** `make publish` builds the ontology and writes `ontologies/tasteo/tasteo.ttl`.
  Committing a change to that file on `main` makes a release: OntoStart checks it
  (OWL 2 DL, HermiT), sets the version IRI, `owl:priorVersion`, the release dates and
  `owl:backwardCompatibleWith` (or `owl:incompatibleWith` when a term was removed),
  commits it back with a copy in `ontologies/tasteo/versions/x.y.z/`, and publishes
  the ontology's page, four RDF syntaxes, the DCAT catalogue and a FOOPS! report to
  GitHub Pages (`gh-pages`). Pull requests are checked without being published.
- **Versions.** The version is `VERSION` in the `Makefile`. Left unchanged, each release
  is the next patch (2.0.1, 2.0.2, ...); raise it (2.1.0, 3.0.0) and that version is
  released as written. `make build` and `make test` never touch
  `ontologies/tasteo/tasteo.ttl`; do not edit it by hand.
- **OBO and OBO Graphs JSON of a release.** OntoStart publishes the RDF syntaxes of each version;
  the OBO and JSON files are built in this repository, and `https://w3id.org/tasteo/tasteo.obo` and
  `tasteo.json` follow `main`. The files of a released version are these, pinned to their commit:

  | Version | OBO | OBO Graphs JSON |
  |---|---|---|
  | 2.2.0 | [tasteo.obo](https://raw.githubusercontent.com/sunchang0124/human_taste_ontology/bc694a0f9a2c4e6b9a70083388586b8ef55128e0/tasteo.obo) | [tasteo.json](https://raw.githubusercontent.com/sunchang0124/human_taste_ontology/bc694a0f9a2c4e6b9a70083388586b8ef55128e0/tasteo.json) |
  | 2.1.0 | [tasteo.obo](https://raw.githubusercontent.com/sunchang0124/human_taste_ontology/c030daa7b36cd3c16628df1979fa7676dd7b82a4/tasteo.obo) | [tasteo.json](https://raw.githubusercontent.com/sunchang0124/human_taste_ontology/c030daa7b36cd3c16628df1979fa7676dd7b82a4/tasteo.json) |
  | 2.0.0 | [tasteo.obo](https://raw.githubusercontent.com/sunchang0124/human_taste_ontology/2994ea5f85a8411c08766920cf9d41d4eb0376e1/tasteo.obo) | [tasteo.json](https://raw.githubusercontent.com/sunchang0124/human_taste_ontology/2994ea5f85a8411c08766920cf9d41d4eb0376e1/tasteo.json) |

  Release 2.2.0 is archived at Zenodo: https://doi.org/10.5281/zenodo.25218119
  (all versions: https://doi.org/10.5281/zenodo.25218118).

- **Documentation.** `docs/` is copied to `about/` on GitHub Pages by
  `.github/workflows/docs-pages.yml`; a browser following a term IRI reaches its WIDOCO entry there.
- **Redirects.** `https://w3id.org/tasteo/` is served by `apache/web/tasteo/.htaccess`,
  generated from `ontostart.yaml` and TasteO's own rules in `w3id/rules.htaccess` (the
  knowledge graphs, shapes, mappings, OBO and JSON files). After changing either, run
  `uvx --from git+https://github.com/micheldumontier/ontostart@v1.18 ontostart htaccess`,
  test with `bash apache/test-redirects.sh --htaccess apache/web/tasteo/.htaccess` (Docker;
  expected redirects in `apache/tests/redirects.tsv`), commit, and run the "Propose
  w3id.org redirects" workflow.

## Licence

- The ontology content (`src/templates/`, `src/imports/`, `src/metadata.ttl`,
  and the generated `tasteo.owl`, `tasteo.obo`, `tasteo.json`) is licensed under
  **CC BY 4.0**.
- Everything under `scripts/` and `tests/` is licensed under the **MIT
  License**.
- The knowledge-graph files carry their sources' licences:
  `kg/tastant-chemtastes.ttl` is **CC BY 4.0** (ChemTastesDB) and
  `kg/tastant-receptors.ttl` is **CC BY-SA 4.0** (Guide to PHARMACOLOGY, whose
  database is ODbL 1.0 and contents CC BY-SA 4.0; ChEMBL, CC BY-SA 3.0); `kg/tasting-yeomans2022.ttl` is **CC BY 4.0** and
  `kg/tasting-mennella2014.ttl` is **CC0 1.0**, as their source datasets are;
  see `kg/README.md` for attribution.
- See `LICENSE` for the licence of every directory.
- **TasteO term IRIs resolve through w3id.org.** Terms are
  `https://w3id.org/tasteo/TASTEO_*` (OBO-style local names, w3id.org base). They moved
  there from `purl.obolibrary.org/obo/` on 2026-11-25 because TasteO is not an OBO
  Foundry ontology, so the OBO PURLs could never resolve. The redirect rules are
  in `apache/web/tasteo/` (see "Publishing") and are live. The rules for the
  IRIs of the two tasting-record files are newer and are served once w3id.org has merged them;
  until then those IRIs lead to `kg/README.md`.

## More

- `docs/findings.md` — the prior-art search, the PATO gap, what the instance
  data does and does not demonstrate, the competency-question results, and
  the full limitations section.
- `docs/pato-gap-report.md` — generated gap table (`scripts/gap_report.py`).
- `docs/interactions.md` — the full taste interaction table, generated by
  `scripts/interactions_md.py` from `src/templates/interactions.tsv`.
- `docs/needs-foodon.md` — generated report of foods with no FoodOn term,
  written by `scripts/profile2rdf.py`.
- `docs/term-requests/` — ready-to-paste upstream new-term requests for PATO
  and FoodOn.
