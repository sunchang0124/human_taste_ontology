# SDD ledger — plan: docs/superpowers/plans/2026-10-16-hto-v2-ontology.md
Spec: docs/superpowers/specs/2026-10-15-hto-v2-eswc-design.md (read).
Pre-flight (shared interfaces):
- T2→T3,T5: hto_common exports (hto, curie_to_iri, EX, EVIDENCE, PMID_RE, DOI_RE, add_provenance, load_curator, template_rows, sheet_rows, bind_all) — T3 imports exactly these; T5 uses add_provenance/load_curator/curie_to_iri. Consistent.
- T1→T7: receptor axiom on HTO:0000131 → HGNC:9584 consumed by cq16 IRI https://identifiers.org/hgnc/9584. Consistent with curie_to_iri.
- T3→T6,T7,T8: rule parents HTO:0000420/0000421 used in T6 new rule, cq12, metrics. Consistent.
- T4→T5: HTO:0000096 becomes AnnotationProperty; T5 NEW_PROPERTIES table in test_profiles_ontology must reflect it (T4 updates that test). Noted.
- T5 widens domain of HTO:0000082/93/94 to HTO:0000440; test_profiles_ontology NEW_PROPERTIES updated in T5. Noted.
Ruling (setup): curators.tsv and SSSOM creator_id use Chang's real ORCID 0000-0001-8325-8848 (from memory, stated 18 Oct 2026) instead of the plan's placeholder — cost if wrong: one string.
Task 0: complete (commits 88988d4..9533a68, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 68 passed, 1 deselected in 7.83s)
Task 1: Ruling: tests/test_imports.py hardcoded the OBO IRI pattern and failed on HGNC terms — changed it to use build_imports.iri_for (same guarantee, one resolver) — cost if wrong: none, test-only.
Task 1: complete (commits 9533a68..cedf0c6, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 72 passed, 1 deselected in 7.48s)
Task 2: complete (commits cedf0c6..a8137c5, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 75 passed, 1 deselected in 7.58s)
Task 3: complete (commits a8137c5..c51c5e8, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 81 passed, 1 deselected in 7.98s)
Task 4: Ruling: 'defined by variant' carries rs IDs only, no allele letters — Ensembl shows TAS2R38 on the minus strand so forward-strand alleles would need a strand flip to match P49A/A262V/V296I; amino-acid states are in the definitions — cost if wrong: an annotation is less specific than it could be.
Task 4: complete (commits c51c5e8..af4ad7c, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 83 passed, 1 deselected in 8.11s)
Task 5: complete (commits af4ad7c..e366abb, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 86 passed, 1 deselected in 8.37s)
Task 6: Ruling: PMID:38147162's abstract supports sucrose, citric acid and NaCl all suppressing FeSO4 metallic sensation, so three rules ship (HTO:0000422 sweetness, 0000423 sourness, 0000424 saltiness suppress metallic taste) instead of the plan's one — cost if wrong: two extra rule classes to obsolete.
Task 6: complete (commits e366abb..d3c6103, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 88 passed, 1 deselected in 8.75s)
Task 7: complete (commits d3c6103..8d30431, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 89 passed, 1 deselected in 9.20s)
Task 8: Ruling: qc_orphan reachability exposed HTO:0000200/0000210/0000240 (parented at IAO:0000030), HTO:0000220 taster group (parented at OBI:0000181 population, newly imported) and HTO:0000410 taste interaction (parented at HTO:0000440 taste claim: an observation is a claim with evidence) — plan said parent, do not allow-list — cost if wrong: a reparenting in a later release.
Task 8: complete (commits 8d30431..6ada275, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 91 passed, 1 deselected in 10.35s)
Task 9: complete (commits 6ada275..a2e199c, tests: /Users/changsun/Documents/human_taste_ontology/.venv/bin/python -m pytest tests/ -q → 91 passed, 1 deselected in 29.05s)
Final review: fresh reviewer (fable), package review-5e94281..a2e199c.diff. Verdict: with fixes.
Final: fixed C1 PAI hung on PMID:12595690 (five haplotypes) — test_only_the_five_kim2003_haplotypes_ship RED→GREEN
Final: fixed I2 claim properties on cohort groups/threshold data — test_published_groups_are_typed_and_carry_prov_but_not_claim_properties RED→GREEN
Final: fixed I3 literature mapped to ECO:0000033 — test_eco_terms_imported_and_mapped (ECO:0000269) RED→GREEN
Final: fixed I4 stale findings §6 — test_findings_cq_table_matches_v2 RED→GREEN
Final: fixed I5 cq16 did not walk diplotype/haplotype — test_cq16_walks_group_to_diplotype_to_haplotype RED→GREEN
Final: fixed I6 detected-by-receptor definition over genes — test_detected_by_receptor_is_defined_over_genes RED→GREEN (per-axiom evidence organism deferred, stated in definition and on HTO:0000500)
Final: fixed I7 lexicon terms without axioms — test_new_terms_carry_an_elicitor_axiom RED→GREEN
Final: fixed I8 interaction-as-claim wording — test_interaction_root_is_labelled_as_an_observation_class RED→GREEN; suite 99/99
Final: Ruling: I1 explained_by points an individual at a rule class — declined; same pattern as entry quality / claim compound / demonstrated with, the OBO instance-data convention; zero-punning is a guarantee about hto.owl (OWL 2 DL), documented in findings §9 — cost if wrong: a reviewer objects to the DL profile of merged graphs.
Final: Ruling: test_published citation assertion changed from literal "PMID:37242298" to the identifiers.org IRI, because non-claim nodes no longer carry source statement — cost if wrong: none, same provenance.
Final: minor (deferred): README/findings minor wording (PR vs OLS fixed; "read in full from its abstract" fixed)
Final: minor (deferred): Makefile comment block on --input typing is now false for interactions.tsv (SC columns) and says I not AI for 0000096
Final: minor (deferred): has haplotype "asserted twice for a homozygote" cannot hold in RDF; defined by variant is the same string on all five haplotypes
Final: minor (deferred): obsoleted terms lack IAO:0100001 term replaced by; metrics counts obsolete individuals inside named individuals
Final: minor (deferred): test_receptors validates the ignored citation column rather than the shipped >A cell
Final: minor (deferred): ID block note — HTO:0000422-424 continue the rule block inside 0000420-0000429
Final: minor (deferred): heterodimers modelled as two independent existentials (note in findings)
Final: minor (deferred): ORCID 0000-0001-8325-8848 entered from memory; Chang to confirm before release
