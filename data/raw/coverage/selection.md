## How the papers were chosen

The rule was fixed before any paper was read.

1. PubMed, searched on 2026-11-25, sorted by publication date, newest first:

   `("descriptive analysis"[tiab] OR "sensory lexicon"[tiab] OR "sensory profile"[tiab] OR "sensory attributes"[tiab]) AND taste[tiab] AND (panel[tiab] OR panelists[tiab] OR assessors[tiab]) AND 2021:2026[dp] AND "pubmed pmc open access"[sb]`

   82 records.
2. Full text fetched from the PMC BioC service. 76 of the 82 records were served; the other 6 were dropped.
3. A paper qualifies when one of its tables (caption and body together) contains one of the words *attribute, descriptor, lexicon, definition, reference* and at least two of *sweet, sour, bitter, salty, umami*. 38 papers qualify.
4. The first 30 in date order are the sample (`data/raw/coverage/papers.tsv`). They were published between 2021 and 2026.

Steps 1 to 4 and the extraction below were run once, on 2026-11-25; no script in the repository repeats them. What is re-run by the build is the scoring of the sheet against the lexicon.

## How the descriptors were entered

- From each paper, every sensory descriptor of its attribute table (lexicon, attribute definitions or, failing that, the attribute names of a sensory results table) was entered as printed, with the table it comes from. A descriptor listed under two modalities of one paper (for example an aroma and a flavour) has one row per modality.
- Every descriptor string was checked by program to occur in the paper's fetched table text.
- One paper (PMID:40361592) prints a quality-grading scoresheet; only its four scored attributes were entered, not the words inside the grade descriptions. One paper (PMID:39063374) is a systematic review that compiles a lexicon from earlier studies and contributes 208 rows, most of them aroma and flavour notes.
- One paper (PMID:40422893) prints each attribute with a group suffix ("sweet-fl", "astringent-af"); the suffix is removed in the `descriptor` column and kept in the note.

## What counts as in scope

TasteO covers taste qualities, chemesthetic qualities (astringency, pungency, cooling, tingling, warming, numbing, carbonation) and temporal taste qualities (aftertaste). A row is out of scope when it is an aroma, a retronasal flavour note, a texture or tactile mouthfeel attribute (body, viscosity, mouth-coating, fattiness as texture), an appearance attribute, an overall-intensity or hedonic attribute. The note of each out-of-scope row says which. A basic-taste or chemesthetic word that a paper files under "flavour" or "texture" is kept in scope. A taste word that a paper files under aftertaste ("sweet" as an aftertaste) is scored as covered by the broader term aftertaste, never as the basic taste. "Spicy" filed under flavour is out of scope, because it may mean a spice note; filed under taste or mouthfeel it is in scope.

The descriptors were extracted with the help of a language model and the scope decisions were made by the curator's rules above; neither was checked by a second person.
