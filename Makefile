JAVA ?= java
PYTHON ?= python3
ROBOT = $(JAVA) -jar bin/robot.jar
# Fixed release version so an offline rebuild keeps the same ontology IRI.
VERSION ?= 2.2.0
PREFIX = --prefix "TASTEO: https://w3id.org/tasteo/TASTEO_" --prefix "HGNC: https://identifiers.org/hgnc/" \
         --prefix "SULO: https://w3id.org/sulo/"
TEMPLATES = $(wildcard src/templates/*.tsv)
SULO_SOURCE = src/imports/sulo-0.2.14.ttl

.PHONY: all build publish reason report test release-check clean imports interactions-doc verify-citations verify-published profiles metrics kg docs-site qa-external coverage tasting

all: build

tmp:
	mkdir -p tmp

# Each template becomes a module, then everything merges.
tmp/%.owl: src/templates/%.tsv | tmp
	$(ROBOT) template --template $< $(PREFIX) --output $@

# The qualities module is the exception: its `SC TASTEO:0000061 some %` column
# references an object property declared in properties.tsv. Templated in
# isolation, ROBOT cannot know TASTEO:0000061 is an object property and emits a
# bare owl:DatatypeProperty declaration for it, which survives the merge and
# makes the released ontology OWL 2 DL invalid through punning. Passing the
# already-built properties module as --input gives ROBOT that context; it is
# used for typing only and none of its axioms are copied into the output. This
# explicit rule takes precedence over the pattern rule above.
tmp/qualities.owl: src/templates/qualities.tsv tmp/properties.owl | tmp
	$(ROBOT) template --input tmp/properties.owl --template $< $(PREFIX) --output $@

tmp/taste-descriptors.ttl: tmp/qualities.owl src/taste-descriptors.rq
	$(ROBOT) query --input $< --query src/taste-descriptors.rq $@

# profiles.tsv (I TASTEO:0000096 / I TASTEO:0000097, AT TASTEO:0000092) and
# interactions.tsv (I TASTEO:0000087 - I TASTEO:0000090) assert properties on named
# individuals, and both rules used to claim that templating them in isolation
# left ROBOT guessing at those properties' types, as it does for qualities.tsv.
# That was never true, and it was measured: for both templates the output is
# byte-identical with and without --input, because ROBOT types the property
# from the `I ` and `A ` column prefixes and needs no external declaration.
# The qualities.tsv rule above is the real case precisely because its
# `SC TASTEO:0000061 some %` column carries no such prefix: built without --input
# it can emit TASTEO:0000061 as owl:DatatypeProperty.
#
# The --input is kept on both rules as a guard against a future column that
# would need the typing, not because either template needs it today. A build
# comment asserting a mechanism that does not exist is the same failure class
# as a citation that does not support its claim, so this one says what is true.
# receptors.tsv parents imported HGNC genes under TasteO grouping classes;
# receptor_axioms.tsv asserts `SC TASTEO:0000062 some %` on qualities. The latter
# needs the properties module for typing, exactly like qualities.tsv.
tmp/receptors.owl: src/templates/receptors.tsv tmp/properties.owl | tmp
	$(ROBOT) template --input tmp/properties.owl --template $< $(PREFIX) --output $@

tmp/receptor_axioms.owl: src/templates/receptor_axioms.tsv tmp/properties.owl | tmp
	$(ROBOT) template --input tmp/properties.owl --template $< $(PREFIX) --output $@

tmp/profiles.owl: src/templates/profiles.tsv tmp/properties.owl | tmp
	$(ROBOT) template --input tmp/properties.owl --template $< $(PREFIX) --output $@

tmp/interactions.owl: src/templates/interactions.tsv tmp/properties.owl | tmp
	$(ROBOT) template --input tmp/properties.owl --template $< $(PREFIX) --output $@

MODULES = $(patsubst src/templates/%.tsv,tmp/%.owl,$(TEMPLATES))

# Bundle the pinned SULO axioms so the release can be reasoned over offline.
# Strip the dependency's ontology-level metadata before merging into TasteO.
tmp/sulo.owl: $(SULO_SOURCE) $(SULO_SOURCE).sha256 | tmp
	shasum -a 256 -c $(SULO_SOURCE).sha256
	$(ROBOT) annotate --input $< --remove-annotations --output $@

build: $(MODULES) tmp/sulo.owl tmp/taste-descriptors.ttl | tmp
	$(ROBOT) merge --input src/metadata.ttl \
	    $(foreach m,$(MODULES),--input $(m)) \
	    $(if $(wildcard src/imports/hto_imports.ttl),--input src/imports/hto_imports.ttl,) \
	    --input tmp/sulo.owl --input src/sulo-relations.ttl --input tmp/taste-descriptors.ttl \
	  reason --reasoner HermiT --equivalent-classes-allowed none \
	  annotate --ontology-iri "https://w3id.org/tasteo/" \
	           --version-iri "https://w3id.org/tasteo/$(VERSION)" \
	           --annotation owl:versionInfo "$(VERSION)" \
	           --annotation http://purl.org/dc/terms/bibliographicCitation "Sun, C. (2026). Human Taste Ontology (TasteO) and taste knowledge graphs, version $(VERSION). https://w3id.org/tasteo/" \
	  --output tasteo.owl
	$(ROBOT) query --input tasteo.owl --update src/obo-export.ru --output tmp/obo-export.owl
	$(ROBOT) convert --input tmp/obo-export.owl --format obo --output tasteo.obo
	$(PYTHON) scripts/obo_idspace.py tasteo.obo
	$(ROBOT) convert --input tasteo.owl --format json --output tasteo.json

# Release: OntoStart releases ontologies/tasteo/tasteo.ttl whenever it changes on main
# (see ontostart.yaml and the README's "Publishing" section). Only this target writes it,
# so ordinary builds and tests never start a release. Raise VERSION first for a minor
# or major release; otherwise OntoStart releases the next patch version.
publish: build
	$(ROBOT) convert --input tasteo.owl --format ttl --output ontologies/tasteo/tasteo.ttl

report: build
	$(ROBOT) report --input tasteo.owl --profile src/report_profile.txt --base-iri "https://w3id.org/tasteo/TASTEO_" --output tmp/report.tsv --fail-on ERROR

validate: build kg
	$(PYTHON) scripts/mappings2rdf.py
	$(PYTHON) scripts/sheet2rdf.py data/raw/example_tasting.csv data/rdf/example.ttl --session example
	$(PYTHON) scripts/profile2rdf.py data/raw/example_profiles.csv data/rdf/profiles.ttl \
	    --tastants data/raw/example_food_tastants.csv \
	    --gap-report docs/needs-foodon.md
	$(PYTHON) scripts/interactions2rdf.py
	$(PYTHON) scripts/validate.py
	$(PYTHON) scripts/shacl_check.py

metrics: validate kg
	$(PYTHON) scripts/metrics.py

test: report validate metrics
	$(PYTHON) -m pytest tests/ -q

# The claim KGs use an RDF/SPARQL contract. The formal OWL checks cover
# tasteo.owl and the rebuilt tasting example, which uses declared TasteO properties.
release-check: test
	$(ROBOT) validate-profile --input tasteo.owl --profile DL --output tmp/release-dl.txt
	$(ROBOT) reason --input tasteo.owl --reasoner HermiT --equivalent-classes-allowed none --output tmp/release-reasoned.owl
	$(PYTHON) scripts/qa/check_release.py --output tmp/release-with-tasting.owl
	$(ROBOT) validate-profile --input tmp/release-with-tasting.owl --profile DL --output tmp/release-with-tasting-dl.txt
	$(ROBOT) reason --input tmp/release-with-tasting.owl --reasoner HermiT --equivalent-classes-allowed none --output tmp/release-with-tasting-reasoned.owl

clean:
	rm -rf tmp tasteo.owl tasteo.obo tasteo.json

interactions-doc:
	$(PYTHON) scripts/interactions_md.py

verify-citations:
	$(PYTHON) scripts/verify_citations.py

# Network. Confirms each printed cell of the curation sheets against the paper's
# full text and stamps the rows it finds; not part of `test`.
verify-published:
	$(PYTHON) scripts/kg/check_published.py

# Converts the *example* sheets only, and writes the committed gap report. To
# convert your own sheet, call the script directly with your own paths (see the
# README): --gap-report is passed explicitly here because docs/needs-foodon.md
# is a committed file rather than the script's default output location.
profiles:
	$(PYTHON) scripts/profile2rdf.py data/raw/example_profiles.csv data/rdf/profiles.ttl \
	    --tastants data/raw/example_food_tastants.csv \
	    --gap-report docs/needs-foodon.md

# Knowledge graphs. Converters are offline; the caches they read were written
# by the resolve_* scripts (network) and are committed.
kg: build
	$(PYTHON) scripts/kg/chemtastes2rdf.py
	$(PYTHON) scripts/kg/receptors2rdf.py --chembl data/raw/kg/chembl_activities.json
	$(PYTHON) scripts/kg/published2rdf.py
	$(PYTHON) scripts/kg/void.py

# Individual-level tasting records from two open datasets. Not part of `kg`: the
# source files are not committed. Fetch them into tmp/tasting/ from the URLs in
# data/raw/tasting/SOURCES.tsv; the converter checks each file's SHA-256.
tasting: build
	$(PYTHON) scripts/tasting/published_tastings.py yeomans2022 kg/tasting-yeomans2022.ttl
	$(PYTHON) scripts/tasting/published_tastings.py mennella2014 kg/tasting-mennella2014.ttl
	$(PYTHON) scripts/kg/void.py

# HTML documentation published from docs/ by GitHub Pages. Not part of `test`:
# WIDOCO stamps the generation date into its pages, so the output is committed
# and regenerated only for a release.
docs-site: build
	rm -rf docs/widoco tmp/widoco-out
	$(JAVA) -jar bin/widoco.jar -ontFile tasteo.owl -outFolder tmp/widoco-out -rewriteAll -webVowl -uniteSections -noPlaceHolderText -lang en
	# WIDOCO writes into a doc/ subfolder when the ontology declares a version IRI.
	if [ -d tmp/widoco-out/doc ]; then cp -R tmp/widoco-out/doc docs/widoco; else cp -R tmp/widoco-out docs/widoco; fi
	$(PYTHON) scripts/schema_svg.py
	touch docs/.nojekyll

# External quality services and the reasoner timing. Network; not part of
# `test`. OOPS! is often unavailable: the report then says "Not run".
qa-external: build
	$(PYTHON) scripts/qa/oops.py --label scan
	$(PYTHON) scripts/qa/foops.py --file --label file
	JAVA=$(JAVA) $(PYTHON) scripts/qa/reasoning.py

# Literature coverage: re-score the descriptor sheet against the current lexicon.
coverage: build
	$(PYTHON) scripts/coverage.py assign
	$(PYTHON) scripts/coverage.py report
