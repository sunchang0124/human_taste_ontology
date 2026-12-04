# TasteO v2 schema

The five layers and the chain they close, as a Mermaid class diagram
(renders on GitHub). Arrows are object properties or `rdfs:subClassOf`;
dotted arrows are annotation or mapping links.

```mermaid
classDiagram
    direction LR
    class HGNC_gene["HGNC gene (imported)"]
    class TasteReceptorGene["TASTEO:0000500 taste receptor gene"]
    class Quality["TASTEO:0000100 perceptual taste quality"]
    class TastantClaim["TASTEO:0000430 tastant taste claim"]
    class AbsenceClaim["TASTEO:0000432 tastant taste absence claim"]
    class ReceptorClaim["TASTEO:0000433 receptor ligand claim"]
    class ActivationClaim["TASTEO:0000434 receptor activation claim"]
    class InhibitionClaim["TASTEO:0000435 receptor inhibition claim"]
    class CompositionClaim["TASTEO:0000431 food composition claim"]
    class ProfileEntry["TASTEO:0000400 taste profile entry"]
    class Interaction["TASTEO:0000410 taste interaction (rule class)"]
    class Observation["observation (instance of a rule)"]
    class TasteClaim["TASTEO:0000440 taste claim"]
    class GroupResult["TASTEO:0000436 group result claim (threshold, intensity, status distribution)"]
    class Study["TASTEO:0000441 published study report"]
    class ChEBI["ChEBI chemical entity (imported)"]
    class Food["FoodOn food (imported) or local IRI"]
    class TasterGroup["TASTEO:0000220 taster group"]
    class Diplotype["TASTEO:0000015 TAS2R38 diplotype"]
    class Haplotype["TASTEO:0000028 TAS2R38 haplotype"]
    class TasterStatus["TASTEO:0000011 taster status"]
    class EvidenceType["TASTEO:0000240 evidence type"]
    class ECO["ECO evidence (imported)"]
    class Source["PMID / DOI IRI"]

    HGNC_gene --|> TasteReceptorGene : subClassOf
    Quality --> TasteReceptorGene : detected by receptor (cited axiom)
    TasteClaim <|-- TastantClaim
    TasteClaim <|-- AbsenceClaim
    TasteClaim <|-- ReceptorClaim
    ReceptorClaim <|-- ActivationClaim
    ReceptorClaim <|-- InhibitionClaim
    AbsenceClaim --> ChEBI : claim compound
    AbsenceClaim --> Quality : claim quality (found absent)
    ReceptorClaim --> ChEBI : claim compound
    ReceptorClaim --> HGNC_gene : claim receptor
    Diplotype --> HGNC_gene : diplotype of gene
    TasteClaim <|-- CompositionClaim
    TasteClaim <|-- ProfileEntry
    TasteClaim <|-- Interaction
    Observation ..> Interaction : rdf:type
    TastantClaim --> ChEBI : claim compound
    TastantClaim --> Quality : claim quality
    TastantClaim --> TasterGroup : claim taster group
    CompositionClaim --> Food : claim food
    CompositionClaim --> ChEBI : claim compound
    Food --> ProfileEntry : has profile entry
    ProfileEntry --> Quality : entry quality
    ProfileEntry --> TasterGroup : holds for group
    ProfileEntry --> Interaction : explained by interaction
    Interaction --> Quality : interaction agent / target (restrictions)
    Observation --> ChEBI : demonstrated with
    TasterGroup --> Diplotype : group defined by diplotype
    TasterGroup ..> TasterStatus : group defined by status (annotation)
    Diplotype --> Haplotype : has haplotype
    GroupResult --> TasterGroup : reported for group
    GroupResult --> Study : reported in study
    GroupResult --> ChEBI : claim compound / mixture agent
    GroupResult --> Quality : claim quality
    GroupResult --> Interaction : supports rule
    GroupResult --> TasterStatus : claim taster status
    TasteClaim --> EvidenceType : has evidence type
    EvidenceType ..> ECO : skos mapping
    TasteClaim ..> Source : prov:wasDerivedFrom
```

The chain the paper argues for runs right to left along the top: a food
contains a compound (composition claim), the compound elicits a quality
(tastant claim), the quality is detected by a receptor gene (cited axiom),
and a taster group defined by that gene's diplotype carries its own level
for the quality (profile entry). `queries/cq16.rq` walks it.

The Tastant KG (`kg/`, November 2026) adds the lower branch: a receptor
activation or inhibition claim links a compound to a receptor gene with the
source's action word and potency, an absence claim records that a compound was
found not to elicit a quality, and `diplotype of gene` lets a query go from a
gene to the diplotype groups defined on it. `queries/cq17.rq` walks that chain
from TAS2R38 agonists to the PAV/AVI taster groups.

The Perception-evidence KG (`kg/perception.ttl`, November 2026) adds the group
result claim: a number a published study reports for a group of tasters, with
its statistic, unit, dispersion and the place in the paper it was read from.
A study group that a paper defines by a TAS2R38 diplotype points at that
diplotype with `has diplotype`, which is how `queries/cq21.rq` gets from a
TAS2R38 agonist in the Tastant KG to the ratings published for PAV/PAV,
PAV/AVI and AVI/AVI groups.

## Upper ontology

The OWL build incorporates a [checksummed copy of SULO 0.2.14](../src/imports/sulo-0.2.14.ttl),
licensed CC0. HermiT classifies the combined ontology offline. Active TasteO
classes reach `sulo:Object` or `sulo:Process`.

A taste stimulus is a spatial object and a tasting and its oral sensory
episode are processes. A perceptual taste quality is a feature of that
sensory episode. A report of zero intensity can name the corresponding descriptor
individual. Reference elicitor annotations support retrieval
of candidate tastants for an assay. The evidence-bearing claims model
observations about specific substances and preparations.

## One tasting

```mermaid
flowchart TD
    session["Tasting session"] -->|hasDirectPart| tasting["Tasting event"]
    session -->|hasDirectPart| reporting["Taste reporting event"]
    tasting -->|precedes| reporting
    tasting -->|hasDirectPart| episode["Oral sensory experience"]
    reporting -->|hasParticipant| percept["Taste percept assertion"]
    reporting -->|hasParticipant| liking["Liking report"]
    percept -->|refersTo| episode
    percept -->|refersTo| descriptor["Taste descriptor"]
    percept -->|hasDirectPart| intensity["Intensity rating"]
    liking -->|refersTo| tasting
    liking -->|hasDirectPart| hedonic["Hedonic rating"]
```

SULO's PRO property chain infers participation by the person and the sample
from their roles. Each role is a participant in the tasting event and points
to its bearer through `sulo:isFeatureOf`. Each scalar rating `sulo:refersTo`
its scale and carries one literal through `sulo:hasValue`. The FoodOn class
from the manifest types the sample. A reported PROP status is a datum about
the taster in the session. Explicit yes and no answers about aftertaste are
boolean values in a finish-phase report. A blank answer yields no report.

Every active local subclass of the perceptual taste quality root is generated
as a descriptor individual with the same IRI. OWL 2 punning keeps the quality
class and its descriptor individual semantically independent. A report can
refer to the Bitterness descriptor and carry a zero score without entailing
that the episode had a bitterness quality. The OBO export keeps the quality
term. OBO Graphs JSON records the descriptor type edge on the class node.

SHACL enforces one reporting event per tasting in the exported sheet graph.
The tasting queries read both the canonical SULO paths and earlier paths.
`make release-check` checks the current tasting data together with `tasteo.owl`
under OWL 2 DL. The claim graphs are validated as RDF.
