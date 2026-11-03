# HTO Tastant KG

Two RDF files that instantiate the Human Taste Ontology's claim classes with
published database content. Built 2026-11-02 by the scripts under
`scripts/kg/`; rebuilt offline with `make kg`.

## 1. What is here

| File | Content | Claims |
|---|---|---|
| `tastant-chemtastes.ttl` | ChemTastesDB v2.1 taste descriptors as `HTO:0000430 tastant taste claim` and `HTO:0000432 tastant taste absence claim`, one per compound and quality | 3,895 present, 770 absent |
| `tastant-receptors.ttl` | Ligand–receptor rows of the IUPHAR/BPS Guide to PHARMACOLOGY and EC50/IC50 potency rows of ChEMBL as `HTO:0000434 receptor activation claim`, `HTO:0000435 receptor inhibition claim` or their parent `HTO:0000433 receptor ligand claim` | 286 activation, 616 inhibition, 29 direction unstated |
| `void.ttl` | VoID description of both files: triples, entities, licence, sources | |

The files are separate because their licences differ (CC BY 4.0 versus
CC BY-SA 4.0); nothing derived from one source is written into the other
file. `docs/qa/metrics.md` holds the full counts, `docs/kg/chemtastes-gaps.md`
the conversion gaps.

## 2. Licences and attribution

| File | Licence | Derived from | Cite |
|---|---|---|---|
| `tastant-chemtastes.ttl` | CC BY 4.0 | ChemTastesDB v2.1, published 2025-03-19, Zenodo [10.5281/zenodo.15051366](https://doi.org/10.5281/zenodo.15051366) | Rojas, C., Ballabio, D., Pacheco Sarmiento, K., Pacheco Jaramillo, E., Mendoza, M., & García, F. (2022). ChemTastesDB: A curated database of molecular tastants. *Food Chemistry: Molecular Sciences*, 4, 100090. https://doi.org/10.1016/j.fochms.2022.100090 |
| `tastant-receptors.ttl` | CC BY-SA 4.0 | IUPHAR/BPS Guide to PHARMACOLOGY 2026.3.1 (published 2026-10-12; ODbL and CC BY-SA 4.0), https://www.guidetopharmacology.org/ ; ChEMBL 37 (CC BY-SA 3.0), https://www.ebi.ac.uk/chembl/ | Guide to PHARMACOLOGY and ChEMBL as their sites ask; each claim carries the source record page and, where the source gives one, the PubMed id |

**ChemTastesDB licence note.** The Zenodo record states CC BY 4.0, and the
readme's licence section is headed "Creative Commons Attribution 4.0", but the
same section then lists "NonCommercial" and "NoDerivatives" terms, which
belong to CC BY-NC-ND. This file is published under CC BY 4.0 as the Zenodo
metadata states, with the readme's preferred citation above, and it is kept
separable so it can be withdrawn without touching the receptor file. A
confirmation request to the maintainer is drafted in
`docs/kg/chemtastesdb-licence-email.md`.

## 3. Evidence model

Every claim in both files carries the evidence type `HTO:0000245 database
record`, mapped to ECO:0000311 *imported information* in
`mappings/hto-eco.sssom.tsv`. The meaning is exact: HTO re-states what the
source database records and did not re-read the primary papers the database
cites, so none of these claims is `literature` evidence in HTO's sense
(ECO:0000269, where the curator read the abstract). What a reader can follow
instead:

- `prov:wasDerivedFrom` the Zenodo DOI and, for 98 of ChemTastesDB's 145
  reference codes, the reference's DOI matched through Crossref
  (`src/kg/chemtastes_references.tsv`; the 47 unmatched are books and book
  chapters without a DOI).
- `prov:wasDerivedFrom` each PubMed id a Guide to PHARMACOLOGY row lists, or
  the ligand's record page when it lists none; `dcterms:source` also names the
  target page.
- `prov:wasDerivedFrom` the ChEMBL document report card and the PubMed id or
  DOI when ChEMBL has one (4 of 11 documents; the rest are patents).
- `HTO:0000093 source statement` quotes the source row (record id, descriptor,
  class, reference codes; or ligand, action, target, assay description).
- `prov:wasAttributedTo` the source database as a `prov:Agent` with its
  homepage, licence and citation; `prov:wasGeneratedBy` the converter run.

Compound nodes follow one policy: the ChEBI class IRI when UniChem knows a
ChEBI id for the PubChem CID, else `https://identifiers.org/pubchem.compound:CID`,
else a local `https://w3id.org/hto/data/compound/<source>/<id>` node. Every
node carries `rdfs:label`, the source identifier as `dcterms:identifier` or
`oboInOwl:hasDbXref`, and `HTO:0000608 canonical SMILES` where the source
gives one.

## 4. How it was built

| Step | Script | Network | Writes |
|---|---|---|---|
| 1 | `scripts/kg/fetch_sources.sh` | Zenodo, Guide to PHARMACOLOGY | `data/raw/kg/ChemTastesDB_*`, `SOURCES.tsv` (sha256), `tmp/kg/gtopdb_*.csv` |
| 2 | `scripts/kg/gtopdb_extract.py` | no | `data/raw/kg/gtopdb_taste_interactions.csv`, `gtopdb_taste_ligands.csv` (human rows on HTO's 39 genes) |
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
| compounds (distinct nodes) | 4,629 |
| resolved to ChEBI | 1,306 |
| PubChem only | 2,590 |
| local or ChEMBL-only nodes | 733 |
| distinct PubMed sources | 168 |
| distinct DOI sources | 99 |

ChemTastesDB record resolution (`docs/kg/chemtastes-gaps.md`): 2,383 records
had a PubChem CID; 967 of the 1,692 without one were found from their SMILES
with a single CID; 725 are unknown to PubChem and get local nodes; none were
stereo-ambiguous. Receptor claims by gene are listed in `docs/qa/metrics.md`;
the largest are TAS2R8 (378, mostly ChEMBL IC50 rows), TAS2R14 (214) and
TAS2R46 (49).

## 6. Queries

`queries/cq17.rq` is the showcase: which compounds activate TAS2R38, which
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
  quality, where ChemTastesDB's references disagree (76 pairs).
- `cq20.rq` lists compounds with receptor-activation evidence whose detected
  quality nobody has claimed for them: candidates for tasting, not predictions
  (164 rows; 42 at TAS2R14, 35 at TRPA1).

```bash
.venv/bin/python scripts/validate.py       # all twenty competency questions over ontology + data + KG
.venv/bin/python scripts/shacl_check.py    # shapes/claims.shacl.ttl over every instance graph
```

## 7. Known limitations

- The descriptor map drops intensity words ("slightly sweet" is a sweetness
  claim) and temporal detail ("bitter aftertaste" is a bitterness claim).
- "Tasteless" and "neutral" are modelled as absence of `HTO:0000110 basic taste
  quality`, not as five separate absence claims.
- When UniChem lists several ChEBI ids for one PubChem CID, the first is
  taken.
- ChEMBL rows from patents cite the document report card only; ChEMBL potency
  rows are limited to EC50/IC50 with a pChEMBL value, so the direction word
  (`agonist (EC50)`, `antagonist (IC50)`) is inferred from the measure type.
- 53 Guide to PHARMACOLOGY rows carry no potency; 29 rows (allosteric
  modulators, one untyped) stay on the parent class because the source does
  not state a direction.
- ChemTastesDB gives no concentrations, so no claim carries one.
- BitterDB is not used (CC BY-NC-ND).
