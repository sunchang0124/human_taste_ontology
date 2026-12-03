# New term request: sweetness, sourness, saltiness, umami as PATO qualities

**Tracker:** https://github.com/pato-ontology/pato/issues
**Requested by:** Chang Sun (GitHub: sunchang0124), Human Taste Ontology (TasteO)
**Date:** 2026-09-17

## Summary

PATO defines `PATO:0002474 bitter` as a quality of taste, but has no sibling
terms for the other three (or four, depending on how umami is counted) basic
tastes. Requesting four new terms as siblings of `PATO:0002474`, i.e. as
qualities under the same taste-quality branch of PATO.

This gap was found while building the Human Taste Ontology (TasteO), which
needed these qualities and, finding none in PATO on searching OLS and the
PATO source on 2026-09-17, defined them locally as `TASTEO:0000111`–`TASTEO:0000115`
with a plan to submit them upstream rather than keep them as an unreviewed
fork of PATO's quality space. TasteO's gap analysis
(`docs/pato-gap-report.md`) found that 33 of TasteO's 34 quality-lexicon terms
have no PATO equivalent; these four are the ones with the clearest claim to
belong in PATO itself, because — unlike TasteO's citrus-specific bitterness
subtypes or contested candidate tastes — they are the remaining three
(four) members of the basic-taste set PATO has already started with
`bitter`.

## Requested terms

Definitions below are copied verbatim from TasteO's quality lexicon
(`src/templates/qualities.tsv`), where they are asserted as subclasses of
`TASTEO:0000110 basic taste quality`, itself a subclass of
`PATO:0001241 physical object quality`.

TasteO asserts no `owl:equivalentClass` axiom to any PATO term, deliberately: its
one exact correspondence, `TASTEO:0000114 bitterness` to `PATO:0002474 bitter`, is
recorded as a `skos:exactMatch` row in `mappings/tasteo-pato.sssom.tsv` rather
than as a logical equivalence in the ontology. If these four terms are
accepted, TasteO would add four `skos:exactMatch` rows in the same mapping file,
in the same style.

### 1. sweetness

> The basic taste quality typically elicited by sucrose and other sugars,
> transduced by the TAS1R2 and TAS1R3 receptor pair.

GO process reference: `GO:0050916` sensory perception of sweet taste.

### 2. sourness

> The basic taste quality typically elicited by citric acid and other
> acids, transduced by proton-sensitive channels of taste receptor cells.

GO process reference: `GO:0050915` sensory perception of sour taste.

### 3. saltiness

> The basic taste quality typically elicited by sodium chloride. The
> epithelial sodium channel is implicated in its transduction, and is well
> supported in rodents, but a substantial part of human salt taste is
> amiloride-insensitive and the channel's role in humans remains contested.

GO process reference: `GO:0050914` sensory perception of salty taste.

### 4. umami

> The basic taste quality typically elicited by L-glutamate and by certain
> ribonucleotides, transduced by the TAS1R1 and TAS1R3 receptor pair.

GO process reference: `GO:0050917` sensory perception of umami taste.

## Where in PATO these should sit

`PATO:0002474 bitter` is not a direct child of a generic quality: it sits under
`PATO:0001329 flavourful`, which in turn sits under `PATO:0000043 flavor`. If
these four terms are meant to be siblings of `bitter` — and the request is that
they should be — then the parent asked for is `PATO:0001329 flavourful`, and
the branch they join is the one rooted at `PATO:0000043 flavor`. Raising this
explicitly rather than leaving it to be asked:

- `PATO:0000043 flavor` — the branch these terms belong in.
- `PATO:0001329 flavourful` — the requested direct parent, matching `bitter`.

A question for PATO maintainers that follows from this: TasteO currently parents
its own quality root `TASTEO:0000100 perceptual taste quality` at
`PATO:0001241 physical object quality`, which was chosen before the
`flavor`/`flavourful` branch was traced. `PATO:0001329 flavourful` may be the
better parent, and TasteO would be glad of a ruling either way. The one hesitation
is direction of attribution: `flavourful` reads as a quality borne by the
substance, whereas TasteO's root is explicitly defined as realised when a human
perceiver tastes the entity. If PATO considers those the same thing, TasteO will
re-parent.

## Why PATO and not elsewhere

The only OBO-style representation of these four qualities currently
findable through OLS is under `NCIT` (a cancer thesaurus — `NCIT:C62182`
Sweet, `NCIT:C150482` Sour, `NCIT:C150480` Salty, `NCIT:C150484` Umami),
which is the wrong home for a general-purpose perceptual quality and is
mapped from TasteO only as `skos:closeMatch`, not reused as the primary term.
PATO already models `bitter` as a quality of taste; these four terms
complete that set using the same pattern PATO already applies to `bitter`.

## Cross-reference

TasteO's own definitions and mappings for these four terms, for anyone
checking this request against the source:

- `src/templates/qualities.tsv` — `TASTEO:0000111`–`TASTEO:0000115`
- `mappings/tasteo-pato.sssom.tsv` — current (necessarily weaker than exact)
  mappings from these TasteO terms to PATO
- `mappings/tasteo-go.sssom.tsv` — mappings to the four GO processes above
- `docs/pato-gap-report.md` — the full gap analysis
- `PATO:0000043 flavor`, `PATO:0001329 flavourful`, `PATO:0002474 bitter` —
  the existing PATO branch this request extends
