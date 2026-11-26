# Paper: ESWC 2027 Resources track

Draft of 2026-11-26 (clarity pass with the academic-humanizer skill; no number, result or citation changed). Build with `make -C paper` (needs `tectonic`); the PDF is `paper/main.pdf`.

## How numbers work

No count that the build produces is typed into the text. Small fixed counts are (thirteen imported ontologies, eight
related resources, five evidence types, seven papers awaiting a check, the four design papers); check them if the
data changes. `numbers.tsv` names, for each number, the generated report it comes from and a
pattern that finds it there. `check_numbers.py` verifies every row, writes `numbers.tex`, and the text uses
`\num{key}`. If a report changes, the build stops and names the number. Tables 1 and 2 and Figure 1 are generated files.

## Before submitting — for Chang

- [ ] Read the whole draft. It was written by Claude from the repository; the voice and the emphasis should be yours.
- [ ] Replace `TODO-ZENODO-DOI` in `sections/abstract.tex` with the Zenodo DOI (see `docs/release/checklist.md`).
- [ ] The paper says the IRIs resolve and the release is archived. That is true only after steps 1–4 of the checklist.
- [ ] Read the section "Use of Generative AI" and make sure it says what you want; ESWC requires the disclosure and a
      tick box in EasyChair.
- [ ] Table 1 (related resources) rests on a reading done by a language-model agent on 2026-11-25. Skim
      `docs/evaluation/comparison.md`, especially BitterDB, FlavorDB2 and the Organoleptic and Sensory Ontology.
- [ ] The cited abstracts were not each re-read against the sentence that cites them. The citations that carry a
      factual claim are: Chandrashekar 2006 (receptor families), Kim 2003 and Bufe 2005 (TAS2R38 haplotypes and
      PTC/PROP), Hayes 2008 (more than TAS2R38), Keast 2003 (taste–taste interactions). All DOIs resolve to the titles
      shown in the reference list.
- [ ] The OOPS! scan is reported as not run. If `make qa-external` succeeds before the deadline, replace that sentence.
- [ ] Page budget: 12 pages of 15 used. Candidates for the spare pages: a worked tasting-event example, a second
      results table (cq22 or cq23), a paragraph on the SSSOM mappings.
- [ ] Abstract and title go to EasyChair by 10 Dec, the PDF by 17 Dec (23:59 AoE).
