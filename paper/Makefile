# Builds the paper. The numbers are checked against the generated reports first;
# a number that drifted from the build stops the build.
PYTHON ?= ../.venv/bin/python

main.pdf: main.tex sections/*.tex references.bib numbers.tsv figures/schema.tex figures/cq21.tex
	$(PYTHON) check_numbers.py
	tectonic main.tex

clean:
	rm -f main.pdf numbers.tex
