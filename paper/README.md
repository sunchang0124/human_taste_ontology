# Paper

Source of the paper that describes release 2.2.0. Build with `make -C paper` (needs `tectonic`); the PDF is `paper/main.pdf`.

## How numbers work

No count that the build produces is typed into the text. Small fixed counts are (thirteen imported ontologies, twelve
related resources, five evidence types, seven papers awaiting a check, the four design papers); check them if the
data changes. `numbers.tsv` names, for each number, the generated report it comes from and a
pattern that finds it there. `check_numbers.py` verifies every row, writes `numbers.tex`, and the text uses
`\num{key}`. If a report changes, the build stops and names the number. Tables 1 and 2 and Figure 1 are generated files.
