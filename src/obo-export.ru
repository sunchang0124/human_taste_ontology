PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX tasteo: <https://w3id.org/tasteo/TASTEO_>

# OBO stanzas allow a single comment. The canonical OWL retains all
# upstream annotations, and the OBO export keeps the first SULO comment
# in lexical order when a SULO entity has more than one.
DELETE { ?term rdfs:comment ?comment }
WHERE {
    ?term rdfs:comment ?comment, ?earlier .
    FILTER(STRSTARTS(STR(?term), "https://w3id.org/sulo/"))
    FILTER(STR(?earlier) < STR(?comment))
};

# OBO retains the quality class and omits the punned descriptor individual.
DELETE { ?descriptor a tasteo:0000044, owl:NamedIndividual }
WHERE  { ?descriptor a tasteo:0000044, owl:NamedIndividual }
