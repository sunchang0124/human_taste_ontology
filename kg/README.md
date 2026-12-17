# TasteO knowledge graphs

RDF files that instantiate the Human Taste Ontology's claim classes. Sections
1 to 7 describe the **Tastant KG**: two files of published database content,
built 2026-11-02. Section 8 describes the **Perception-evidence KG**: one file
of group results read from published human studies, built 2026-11-25. All are
produced by the scripts under `scripts/kg/` and rebuilt offline with `make kg`. The two
tasting-record files (last section) are built by `make tasting` from two open
datasets that are downloaded, not committed.

## 1. What is here

| File | Content | Claims |
|---|---|---|
| `tastant-chemtastes.ttl` | ChemTastesDB v2.1 taste descriptors as `TASTEO:0000430 tastant taste claim` and `TASTEO:0000432 tastant taste absence claim`, one per compound and quality | 3,895 present, 770 absent |
| `tastant-receptors.ttl` | Ligand–receptor rows of the IUPHAR/BPS Guide to PHARMACOLOGY and EC50/IC50 potency rows of ChEMBL as `TASTEO:0000434 receptor activation claim`, `TASTEO:0000435 receptor inhibition claim` or their parent `TASTEO:0000433 receptor ligand claim` | 286 activation, 616 inhibition, 29 direction unstated |
| `perception.ttl` | Group results of published human taste studies (section 8) | see section 8 |
| `void.ttl` | VoID description of the graph files (five datasets): triples, entities, licence, sources | |

The files are separate because their licences differ (CC BY 4.0 versus
ODbL / CC BY-SA 4.0); nothing derived from one source is written into the
other file. `docs/qa/metrics.md` holds the full counts, `docs/kg/chemtastes-gaps.md`
the conversion gaps.

## 2. Licences and attribution

| File | Licence | Derived from | Cite |
|---|---|---|---|
| `tastant-chemtastes.ttl` | CC BY 4.0 | ChemTastesDB v2.1, published 2025-03-19, Zenodo [10.5281/zenodo.15051366](https://doi.org/10.5281/zenodo.15051366) | Rojas, C., Ballabio, D., Pacheco Sarmiento, K., Pacheco Jaramillo, E., Mendoza, M., & García, F. (2022). ChemTastesDB: A curated database of molecular tastants. *Food Chemistry: Molecular Sciences*, 4, 100090. https://doi.org/10.1016/j.fochms.2022.100090 |
| `tastant-receptors.ttl` | ODbL 1.0 (database) and CC BY-SA 4.0 (contents), as the Guide to PHARMACOLOGY licenses its downloads; the ChEMBL rows are CC BY-SA 3.0, upgradeable to 4.0 | IUPHAR/BPS Guide to PHARMACOLOGY 2026.3.1 (published 2026-10-12), https://www.guidetopharmacology.org/ ; ChEMBL 37, https://www.ebi.ac.uk/chembl/ | Guide to PHARMACOLOGY and ChEMBL as their sites ask; each claim carries the source record page and, where the source gives one, the PubMed id |

**ChemTastesDB licence note.** The Zenodo record states CC BY 4.0, and the
readme's licence section is headed "Creative Commons Attribution 4.0", but the
same section then lists "NonCommercial" and "NoDerivatives" terms, which
belong to CC BY-NC-ND. This file is published under CC BY 4.0 as the Zenodo
metadata states, with the readme's preferred citation above, and it is kept
separable so it can be withdrawn without touching the receptor file. A
confirmation request was sent to the maintainer on 2026-11-25.

## 3. Evidence model

Every claim in both files carries the evidence type `TASTEO:0000245 database
record`, mapped to ECO:0000311 *imported information* in
`mappings/tasteo-eco.sssom.tsv`. The meaning is exact: TasteO re-states what the
source database records and did not re-read the primary papers the database
cites, so none of these claims is `literature` evidence in TasteO's sense
(ECO:0000269, where the curator read the abstract). What a reader can follow
instead:

- `prov:wasDerivedFrom` the Zenodo DOI. The references a record cites are
  attached as `dcterms:references` (for 98 of ChemTastesDB's 145 reference
  codes, the DOI matched through Crossref in `src/kg/chemtastes_references.tsv`;
  the 47 unmatched are books and book chapters without a DOI). They are
  cited, not claimed as derivation, because ChemTastesDB lists references per
  record: a record such as "Sweet(8); Non-sweet" cites papers that support only
  one of its two claims, and the record does not say which.
- `prov:wasDerivedFrom` each PubMed id a Guide to PHARMACOLOGY row lists, or
  the ligand's record page when it lists none; `dcterms:source` also names the
  target page.
- `prov:wasDerivedFrom` the ChEMBL document report card and the PubMed id or
  DOI when ChEMBL has one (4 of 11 documents; the rest are patents).
- `TASTEO:0000093 source statement` quotes the source row (record id, descriptor,
  class, reference codes; or ligand, action, target, assay description).
- `prov:wasAttributedTo` the source database as a `prov:Agent` with its
  homepage, licence and citation; `prov:wasGeneratedBy` the converter run.

Compound nodes follow one policy: the ChEBI class IRI when UniChem knows a
ChEBI id for the PubChem CID, else `https://identifiers.org/pubchem.compound:CID`,
else a local `https://w3id.org/tasteo/data/compound/<source>/<id>` node. Every
node carries `rdfs:label`, the source identifier as `dcterms:identifier` or
`oboInOwl:hasDbXref`, and `TASTEO:0000608 canonical SMILES` where the source
gives one.

## 4. How it was built

| Step | Script | Network | Writes |
|---|---|---|---|
| 1 | `scripts/kg/fetch_sources.sh` | Zenodo, Guide to PHARMACOLOGY | `data/raw/kg/ChemTastesDB_*`, `SOURCES.tsv` (sha256), `tmp/kg/gtopdb_*.csv` |
| 2 | `scripts/kg/gtopdb_extract.py` | no | `data/raw/kg/gtopdb_taste_interactions.csv`, `gtopdb_taste_ligands.csv` (human rows on TasteO's 39 genes) |
| 3 | `scripts/kg/chembl_fetch.py` | ChEMBL REST | `data/raw/kg/chembl_activities.json` (EC50/IC50 rows with a pChEMBL value on 27 human taste receptors) |
| 4 | `scripts/kg/resolve_compounds.py` | PubChem PUG REST, UniChem | `src/kg/compound_ids.tsv` (resumable cache) |
| 5 | `scripts/kg/resolve_references.py` | Crossref | `src/kg/chemtastes_references.tsv` |
| 6 | `make kg` → `chemtastes2rdf.py`, `receptors2rdf.py --chembl`, `void.py` | no | `kg/*.ttl`, `docs/kg/chemtastes-gaps.md` |

Steps 1, 3, 4 and 5 ran once and their outputs are committed; step 6 reads
only committed files and fails, naming the row, when a record is missing from
a cache, a taste descriptor is not in `src/kg/chemtastes_descriptors.tsv`, or a
Guide to PHARMACOLOGY action word is not in `src/kg/receptor_actions.tsv`.

## 5. Numbers

From `docs/qa/metrics.md` (generated):

| Measure | Count |
|---|---|
| compounds (distinct nodes) | 4,699 |
| resolved to ChEBI | 1,303 |
| PubChem only | 1,923 |
| local or ChEMBL-only nodes | 1,473 |
| distinct PubMed sources | 168 |
| distinct DOI sources (derived from or cited) | 99 |

ChemTastesDB record resolution (`docs/kg/chemtastes-gaps.md`): 2,383 records
had a PubChem CID. ChemTastesDB's SMILES carry no stereochemistry, so for the
1,692 records without a CID the SMILES lookup returns PubChem's
stereo-unspecified parent record: 227 of those parents have fully defined
stereochemistry and are used as the node; 740 have undefined stereocentres
and may stand for several isomers, so the record keeps a local node with the
parent CID as a cross-reference only (`cid_status = ambiguous`); for 725 the
flat SMILES matches no PubChem record. Thirteen nodes still hold more than
one record because ChemTastesDB assigns one CID to both members of a
stereoisomer pair; the seven whose records disagree on taste are listed in
the gap report. Receptor claims by gene are listed in `docs/qa/metrics.md`;
the largest are TAS2R8 (378, mostly ChEMBL IC50 rows), TAS2R14 (214) and
TAS2R46 (49).

## 6. Queries

`queries/cq17.rq` asks: which compounds activate TAS2R38, which
quality that receptor detects, and which TAS2R38 diplotype groups therefore
perceive them differently. It walks a receptor activation claim to the gene,
the gene's `detected by receptor` axiom to the quality, the gene's `diplotype
of gene` axiom to the diplotype class, and `group defined by diplotype` to the
taster groups. Five of its fourteen rows:

| compound | action | potency | quality | groups |
|---|---|---|---|---|
| CHEBI:64317 isoproterenol | agonist (EC50) | 8.31 | thiourea bitterness | PAV/PAV, PAV/AVI, AVI/AVI |
| CHEBI:46261 phenylthiocarbamide | agonist | 5.68 | thiourea bitterness | PAV/PAV, PAV/AVI, AVI/AVI |
| CHEBI:8502 6-propyl-2-thiouracil | agonist | 5.68 | thiourea bitterness | PAV/PAV, PAV/AVI, AVI/AVI |
| CHEBI:188350 acetylthiourea | agonist (EC50) | 4.82 | thiourea bitterness | PAV/PAV, PAV/AVI, AVI/AVI |
| CHEBI:183227 goitrin | agonist | 4.19 | thiourea bitterness | PAV/PAV, PAV/AVI, AVI/AVI |

- `cq18.rq` counts compounds per quality and polarity (15 rows).
- `cq19.rq` lists compounds claimed both to elicit and not to elicit the same
  quality, where ChemTastesDB's references disagree (73 pairs).
- `cq20.rq` lists compounds with receptor-activation evidence whose detected
  quality nobody has claimed for them: candidates for tasting, not predictions.
  The match is by compound node, so a salt or a stereoisomer of a compound
  that does carry a taste claim is listed separately (denatonium, held by
  ChemTastesDB only as its salts, appears as a bitterness candidate); read the
  list as a screen to check by hand.

```bash
.venv/bin/python scripts/validate.py       # all twenty-six competency questions over ontology + data + KG
.venv/bin/python scripts/shacl_check.py    # shapes/claims.shacl.ttl over every instance graph
```

## 7. Known limitations

- The descriptor map drops intensity words ("slightly sweet" is a sweetness
  claim) and temporal detail ("bitter aftertaste" is a bitterness claim).
- "Tasteless" and "neutral" are modelled as absence of `TASTEO:0000110 basic taste
  quality`, not as five separate absence claims.
- When UniChem lists several ChEBI ids for one PubChem CID, the first is
  taken. Stereo-flat records (740) are not merged with their isomers, so a
  query by compound may have to follow the `PubChem:` cross-reference.
- ChEMBL rows from patents cite the document report card only; ChEMBL potency
  rows are limited to EC50/IC50 with a pChEMBL value, so the direction word
  (`agonist (EC50)`, `antagonist (IC50)`) is inferred from the measure type.
- 53 Guide to PHARMACOLOGY rows carry no potency. The 28 allosteric-modulator
  rows keep the source's direction in `ligand action` ("allosteric modulator
  (positive)" or "(negative)") but stay on the parent class `receptor ligand
  claim`, because a modulator alone neither activates nor inhibits the
  receptor; one untyped row stays there too. A potency computed from a range
  says so in `potency type` ("midpoint of range"), and one reported as an
  inequality says "(bound)".
- ChemTastesDB gives no concentrations, so no claim carries one.
- BitterDB is not used (CC BY-NC-ND).

## 8. Perception-evidence KG

`perception.ttl` (CC BY 4.0) records what published studies report for groups
of human tasters. It contains extracted numbers and TasteO's own curation, and no
source text.

**What a claim is.** One number printed in a paper is one `TASTEO:0000436 group
result claim`, of one of three kinds:

| Class | States | Example |
|---|---|---|
| `TASTEO:0000437 group threshold claim` | a summary of the thresholds measured in a group | mean sucrose detection threshold, 5.5 mM, SE 0.8, n = 60 |
| `TASTEO:0000438 group intensity claim` | a summary of intensity ratings, alone or with a mixture agent | PROP 3.2 mM rated 74.75 on the LMS by the PAV/PAV group |
| `TASTEO:0000439 taster status distribution claim` | how many of a group were assigned a PROP taster status | 57 of 160 mothers were non-tasters |

Each claim carries the value as printed (`summary value`), its `summary
statistic`, `value unit`, the `dispersion value` and `dispersion type` when the
paper prints one, the group (`reported for group`, with `group size`), the
study (`reported in study`, a `TASTEO:0000441 published study report`), the `source locator` ("Table 2") and, where they
apply, compound, quality, stimulus, method, threshold kind, mixture agent and
the interaction rule the result bears on (`supports rule`). No value is
converted, back-transformed, averaged or read off a figure.

**Evidence.** Every claim has the evidence type `TASTEO:0000241 literature`
(ECO:0000269): the table or passage was read. This is the difference from the
Tastant KG, whose claims are `database record`. `prov:wasDerivedFrom` and
`dcterms:source` give the PubMed IRI.

**The check rule.** A value is typed once, into a curation sheet
(`data/raw/published/pmid<id>.csv`), together with the cell exactly as the
paper prints it. A sheet row becomes a claim only when its `checked` column
holds a stamp:

- `machine:<date>` is written by `make verify-published`
  (`scripts/kg/check_published.py`), which fetches the paper's full text from
  the PMC BioC service and stamps the row if the printed cell occurs in it. A
  cell with one wrong digit is not found and is reported, as is a cell found
  more than once; the row's `value` and `dispersion` must themselves be numbers
  of the printed cell. Stamped rows are re-checked on every run. The check confirms
  that the cell is in the paper; that it belongs to the stated group and
  stimulus rests on the curator's reading of the table.
- `human:<initials>:<date>` is typed by a person who compared the row with
  the paper, for papers the BioC service does not serve.

Rows without a stamp are left out of the graph and listed, with file and line,
in `docs/kg/perception-gaps.md`, next to the studies that were examined and
not curated.

**Groups.** A study group is a local node. It is linked to one of the
ontology's three TAS2R38 diplotypes only when its printed label is exactly
PAV/PAV, PAV/AVI or AVI/AVI (in either order). Pooled groups ("PAV/AVI or
AVI/AVI"), rare diplotypes (AAI/AVI) and two-site haplotype pairs (AV/PA) get
a local diplotype individual carrying the printed label.

**Build.**

| Step | Script | Network | Writes |
|---|---|---|---|
| 1 | curation by hand | PubMed, PMC | `data/raw/published/studies.tsv`, `pmid<id>.csv`, `src/kg/published_compounds.tsv` |
| 2 | `make verify-published` | PMC BioC | stamps in the sheets |
| 3 | `make kg` → `published2rdf.py` | no | `kg/perception.ttl`, `docs/kg/perception-gaps.md` |

**Queries.** With these four, `scripts/validate.py` ran twenty-four competency questions (twenty-six with the tasting records below).

- `cq21.rq`: for compounds with a TAS2R38 activation claim in the Tastant KG,
  the group results published for groups defined by a TAS2R38 diplotype. The
  two graphs are joined on the compound node.
- `cq22.rq`: for each interaction rule, the target's rating alone and in the
  mixture, from the same study and group.
- `cq23.rq`: PROP taster-status counts by study population and country.
- `cq24.rq`: sucrose detection thresholds printed in a concentration unit.

**Limits.** Counts are in `docs/qa/metrics.md`. Results from different studies
are not comparable without reading their methods: scales, stimuli and
procedures differ, and several values are step scores or transformed ratings,
which the unit says. The samples are those the papers happened to tabulate,
not a representative sample of populations. `docs/findings.md` §11 gives the
detail.

## Tasting records of individual people

`kg/tasting-yeomans2022.ttl` and `kg/tasting-mennella2014.ttl` are conversions
of two open datasets in which one row is one person. They were made to
exercise the tasting-event model on data the project did not collect.

**Attribution.**

| File | Source dataset | Paper | Licence |
|---|---|---|---|
| `tasting-yeomans2022.ttl` | Yeomans M, Vi CT, Mohammed N, Armitage R. Data from research article "Re-evaluating how sweet-liking and PROP-tasting are related". University of Sussex. [doi:10.25377/sussex.14822634.v1](https://doi.org/10.25377/sussex.14822634.v1) | Physiology & Behavior 246:113702 (2022), [doi:10.1016/j.physbeh.2022.113702](https://doi.org/10.1016/j.physbeh.2022.113702) | CC BY 4.0 |
| `tasting-mennella2014.ttl` | Mennella JA, Reed DR, Roberts KM, Mathew PS, Mansfield CJ. Data from: Age-related differences in bitter taste and efficacy of bitter blockers. Dryad. [doi:10.5061/dryad.1jb04](https://doi.org/10.5061/dryad.1jb04) | PLoS ONE 9(7):e103107 (2014), [doi:10.1371/journal.pone.0103107](https://doi.org/10.1371/journal.pone.0103107) | CC0 1.0 |

**What is converted.**

- Yeomans 2022: each of 236 adults rated six solutions (sodium chloride 0.01,
  0.1 and 1.0 M; PROP 0.032, 0.32 and 3.2 mM) on the gLMS. One tasting event
  per person and solution (1,416), each with its roles, experience, reporting
  event, percept assertion and intensity rating. The rating is of overall
  intensity, so the assertion names no quality. The authors' PROP taster
  status (from the rating of the strongest PROP solution) is a reported PROP
  status datum.
- Mennella 2014: for each of 271 people (118 mothers, 153 children), the
  lowest of three PROP concentrations (56, 180, 560 µM) reported as bitter is
  a `detection threshold datum`; a person who reported none as bitter gets a
  `detection threshold above tested range datum` whose value is 560 µM. The
  source calls the measure both a bitterness threshold and a detection
  threshold; in TasteO's terms it is closer to a recognition threshold, and a
  later release will revisit the class. The
  genotype at TAS2R38 position 49 (rs713598) is a `TAS2R38 position 49
  genotype assertion` with the value `A:A`, `A:P` or `P:P`.

**What is left out.** Age, sex, BMI and questionnaire scores (Yeomans);
schooling, sibling grouping and the paired comparisons with bitter blockers
(Mennella). The Monell participant numbers are assigned by the converter in
file order and are not the source identifiers. The Monell records include
children; the source released them without identifiers under CC0.

**Build.** The source files are not committed. `data/raw/tasting/SOURCES.tsv`
gives each file's URL, DOI, licence and SHA-256. Save them as
`tmp/tasting/yeomans2022.csv` and `tmp/tasting/mennella2014.xlsx`, then run
`make tasting`. The converter (`scripts/tasting/published_tastings.py`)
refuses a file whose hash differs.

**Queries.** `cq25.rq`: mean intensity of each PROP solution by recorded
taster status. The status was assigned from the strongest solution's rating,
so this tests the model and is not a finding. `cq26.rq`: for a compound with
a receptor activation claim, people counted by genotype at that receptor's
gene and by threshold for that compound. `scripts/validate.py` now runs
twenty-six competency questions.

**Limits.** The Monell measure is the first of three ascending concentrations
reported as bitter, which is a coarse measure. One
typed site does not determine the TAS2R38 haplotype.
