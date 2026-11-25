# Release checklist — the steps only Chang can do

Everything below changes something outside this machine, so none of it has been
done. Do the steps in order; each names the file to use. Tick as you go.

Before you start: read `SUSTAINABILITY.md` and `CITATION.cff`. They make
commitments in your name (maintenance, at least one release a year, your
affiliation and ORCID). Change anything you do not want to promise.

## 1. Publish the repository (10 min) — do this first

- [ ] `sudo xcodebuild -license` (once; unblocks `git` after the OS update).
- [ ] Merge `feat/v2-eswc` into `main` and push:
      `git checkout main && git merge --ff-only feat/v2-eswc && git push origin main`
      (if fast-forward is refused, ask before forcing anything).
- [ ] On GitHub: Settings → General → make the repository **public**.

The redirect rules point at the `main` branch, so the files must be there.

## 2. Turn on the documentation site (2 min)

- [ ] GitHub: Settings → Pages → Source "Deploy from a branch", branch `main`,
      folder `/docs`. Save.
- [ ] After a few minutes, open
      https://sunchang0124.github.io/human_taste_ontology/ — you should see the
      HTO landing page, and "Documentation" should open the term list.

Note: Pages publishes everything under `docs/`, including the working notes in
`docs/superpowers/` and `docs/findings.md`. They are public anyway once the
repository is public.

## 3. Ask for the permanent identifiers (15 min; then wait for a merge)

File this early: a w3id.org maintainer has to merge it, which can take days.

- [ ] Fork https://github.com/perma-id/w3id.org
- [ ] In the fork, create the folder `hto/` and copy into it
      `docs/release/w3id/.htaccess` and `docs/release/w3id/README.md`.
- [ ] Open a pull request titled "Add /hto/ (Human Taste Ontology)".
- [ ] When it is merged, check in a browser:
      https://w3id.org/hto/HTO_0000111 → the documentation entry for sweetness;
      and in a terminal: `curl -sIL https://w3id.org/hto/hto.owl | grep -i location`
      → a `raw.githubusercontent.com/.../hto.owl` address.
- [ ] Tell Claude it is merged, so the FOOPS! check can be re-run on the
      resolving IRI (`make qa-external`).

## 4. Tag the release and get a DOI (15 min)

- [ ] Log in to https://zenodo.org with GitHub; under GitHub settings in
      Zenodo, switch the repository **on**. (Do this before creating the release.)
- [ ] `git tag -a v2.0.0 -m "HTO 2.0.0 (2026-12-01)" && git push origin v2.0.0`
- [ ] On GitHub: Releases → Draft a new release → choose tag `v2.0.0` → Publish.
      Zenodo archives it automatically, using `.zenodo.json`.
- [ ] Check the versioned address now works:
      `curl -sIL https://w3id.org/hto/2026-12-01/hto.owl | grep -i location` (it needs the tag, so it fails before this step).
- [ ] Copy the DOI Zenodo shows (use the "all versions" DOI) and give it to
      Claude: it goes into `CITATION.cff`, `README.md` and the paper.

## 5. After submission (not needed for the deadline)

- [ ] BioPortal: https://bioportal.bioontology.org → Submit New Ontology,
      upload `hto.owl`, acronym `HTO`.
- [ ] Linked Open Vocabularies: https://lov.linkeddata.es/dataset/lov/suggest →
      suggest `https://w3id.org/hto/hto.owl`.
- [ ] FoodOn term requests: file the drafts in `docs/term-requests/` as issues
      at https://github.com/FoodOntology/foodon/issues

## 6. The paper

- [ ] 10 Dec: submit title and abstract on EasyChair (text in `paper/`).
- [ ] 17 Dec: submit the PDF.

## Decisions the review left for you

- [ ] `mappings/hto-pato.sssom.tsv` maps HTO bitterness to PATO bitter as an **exact** match, and HTO's root quality
      is a PATO quality of the tasted thing. The paper now says exactly that. If you want HTO to mean "the percept, not a
      property of the substance", the mapping should become a close match and the root definition should change.
- [ ] Pages will publish `docs/kg/chemtastesdb-licence-email.md`, which contains the ChemTastesDB maintainer's email
      address, and `docs/superpowers/plans/2026-09-17-hto.md`, which still contains the ten wrong PubMed identifiers
      (kept as history). Move or remove them before step 2 if you do not want them on the site.
- [ ] `.zenodo.json` fixes version 2.0.0 and the date 2026-12-01; change both before any later release.
- [ ] `SUSTAINABILITY.md` says the repository is public. It already is on GitHub (the `main` branch); the new work is not
      there until step 1.
- [ ] Redirects send RDF clients to raw GitHub files (served as plain text). GitHub Pages could serve
      `docs/widoco/ontology.owl` with a proper RDF media type instead; worth changing before the w3id pull request if
      you want a better FAIR score.

## Still open from earlier

- [ ] Confirm your ORCID is 0000-0001-8325-8848 (it is in `src/curators.tsv`,
      `CITATION.cff`, `.zenodo.json`, the mapping files and every claim).
- [ ] ChemTastesDB licence: email sent 2026-11-25; pass on the reply.
- [ ] Optional: check the rows in `docs/kg/perception-gaps.md` against the papers.
