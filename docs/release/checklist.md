# Release checklist — the steps only Chang can do

Everything below changes something outside this machine, so none of it has been
done. Do the steps in order; each names the file to use. Tick as you go.

Before you start: read `SUSTAINABILITY.md` and `CITATION.cff`. They make
commitments in your name (maintenance, at least one release a year, your
affiliation and ORCID). Change anything you do not want to promise.

## 1. Publish the repository (10 min) — do this first

- [ ] `sudo xcodebuild -license` (once; unblocks `git` after the OS update).
- [ ] Merge the release branch into `main` and push (if fast-forward is refused, ask before forcing anything).
- [ ] On GitHub: Settings → General → make the repository **public**.

The rules for the knowledge graphs point at the `main` branch, so the files must be there.

## 2. Publish with OntoStart (10 min, after merging the OntoStart pull request)

Merging runs the `ontostart` workflow: it checks `ontologies/tasteo/tasteo.ttl` (OWL 2 DL,
HermiT), releases 2.0.0 and publishes it to the `gh-pages` branch; `docs-pages` then copies
`docs/` to `gh-pages/about/`.

- [ ] GitHub: Settings → Pages → Source "Deploy from a branch", branch `gh-pages`,
      folder `/`. Save.
- [ ] After a few minutes, open https://sunchang0124.github.io/human_taste_ontology/tasteo/
      (the ontology's page) and https://sunchang0124.github.io/human_taste_ontology/about/
      (the landing page and WIDOCO documentation).

## 3. Ask for the permanent identifiers (15 min; then wait for a merge)

File this early: a w3id.org maintainer has to merge it, which can take days.

- [ ] GitHub: Settings → Environments → New environment `ontostart-secrets`; under
      deployment branches allow only `main`. Add the secret `W3ID_TOKEN`: a classic
      personal access token (https://github.com/settings/tokens) with the scopes
      `public_repo` and `workflow`.
- [ ] Fork https://github.com/perma-id/w3id.org (or sync your fork).
- [ ] Actions → "Propose w3id.org redirects" → Run workflow. It tests
      `apache/web/tasteo/.htaccess` in Apache and opens the pull request that adds `ids/tasteo/`.
- [ ] When it is merged, check: `bash apache/test-redirects.sh --url https://w3id.org/tasteo`,
      and in a browser https://w3id.org/tasteo/TASTEO_0000111 → the WIDOCO entry for sweetness.
- [ ] Actions → ontostart → Run workflow (no bump): the FOOPS! report, which could not be
      made before the IRI resolved, is made now.

The rules for the knowledge graphs, shapes, mappings and the OBO/JSON files are in
`w3id/rules.htaccess`; after changing them, run `ontostart htaccess` (see the README's
"Publishing" section) and propose the redirects again.

## 4. Tag the release and get a DOI (15 min)

- [ ] Log in to https://zenodo.org with GitHub; under GitHub settings in
      Zenodo, switch the repository **on**. (Do this before creating the release.)
- [ ] `git tag -a v2.0.0 -m "TasteO 2.0.0 (2026-12-01)" && git push origin v2.0.0`
- [ ] On GitHub: Releases → Draft a new release → choose tag `v2.0.0` → Publish.
      Zenodo archives it automatically, using `.zenodo.json`.
- [ ] Copy the DOI Zenodo shows (use the "all versions" DOI) and give it to
      Claude: it goes into `CITATION.cff`, `README.md` and the paper.

## 5. After the first release

- [ ] BioPortal: https://bioportal.bioontology.org → Submit New Ontology,
      upload `tasteo.owl`, acronym `TasteO`.
- [ ] Linked Open Vocabularies: https://lov.linkeddata.es/dataset/lov/suggest →
      suggest `https://w3id.org/tasteo/`.
- [ ] FoodOn term requests: file the drafts in `docs/term-requests/` as issues
      at https://github.com/FoodOntology/foodon/issues

## 6. The paper

- [ ] Submit title and abstract (text in `paper/`), then the PDF.

## Decisions the review left for you

- [ ] `mappings/tasteo-pato.sssom.tsv` maps TasteO bitterness to PATO bitter as an **exact** match, and TasteO's root quality
      is a PATO quality of the tasted thing. The paper now says exactly that. If you want TasteO to mean "the percept, not a
      property of the substance", the mapping should become a close match and the root definition should change.
- [ ] Pages will publish `docs/superpowers/plans/2026-09-17-hto.md`, which still contains the ten wrong PubMed identifiers
      (kept as history). Move or remove them before step 2 if you do not want them on the site.
- [ ] `.zenodo.json` fixes version 2.0.0 and the date 2026-12-01; change both before any later release.
- [ ] `SUSTAINABILITY.md` says the repository is public. It already is on GitHub (the `main` branch); the new work is not
      there until step 1.

## Still open from earlier

- [ ] Confirm your ORCID is 0000-0001-8325-8848 (it is in `src/curators.tsv`,
      `CITATION.cff`, `.zenodo.json`, the mapping files and every claim).
- [ ] ChemTastesDB licence: email sent 2026-11-25; pass on the reply.
- [ ] Optional: check the rows in `docs/kg/perception-gaps.md` against the papers.
