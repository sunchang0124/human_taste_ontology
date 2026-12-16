# Sustainability plan

How the Human Taste Ontology (TasteO) and its knowledge graphs are kept alive
from release 2.0.0 onwards.

## Maintainer

Chang Sun, Department of Advanced Computing Sciences, Maastricht University
(ORCID [0000-0001-8325-8848](https://orcid.org/0000-0001-8325-8848), GitHub
`sunchang0124`). The repository is public; anyone can fork it and rebuild every
released file from the committed sources with `make test`.

## Where the resource lives

- **Identifiers:** `https://w3id.org/tasteo/`, a permanent-identifier service
  independent of the hosting. If the repository moves, only the redirect rules
  in the w3id.org repository change; the IRIs stay the same.
- **Source and releases:** GitHub. Every change to the published ontology is
  released by OntoStart with its own version IRI and kept in
  `ontologies/tasteo/versions/`; releases that are cited also get a Git tag, starting with
  `v2.2.0`.
- **Archive:** each tagged release is deposited in Zenodo and receives a DOI
  (2.2.0: https://doi.org/10.5281/zenodo.25218119),
  so a release outlives the repository.

## Release cadence

- A release whenever the ontology or a knowledge graph changes in content;
  at least one per year, which also refreshes the tastant graph against the
  current ChemTastesDB, Guide to PHARMACOLOGY and ChEMBL releases.
- Versions are numbered (`2.0.0`) in the version IRI
  (`https://w3id.org/tasteo/2.0.0`) and in the Git tag. A change that removes
  or redefines a term raises the first number (`VERSION` in the Makefile);
  otherwise OntoStart releases the next patch number.

## Term policy

- A term IRI is never reused. A term that is no longer wanted is made
  obsolete (`owl:deprecated true`, with `term replaced by` where one successor
  exists); it is never deleted.
- Every term has a label, a definition and a definition source; the build
  fails otherwise.

## Issue policy

- Requests for terms, corrections to claims and questions go to the GitHub
  issue tracker of the repository.
- A report that a claim misstates its source is treated as a defect: the row
  is corrected or withdrawn in the next release, and the change is listed in
  the release notes.
- A request from a source database to withdraw derived content is honoured in
  the next release; each derived file is separate so it can be withdrawn alone.

## What keeps the content honest over time

- Every claim carries its source and an evidence type.
- A number from a published study enters the perception graph only when it is
  found in the paper's full text by the checker or confirmed by a named person.
- `make test` runs the ROBOT report, 26 competency questions, the SHACL shapes
  and the test suite; a release is cut only when it is green.
