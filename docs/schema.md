# HTO v2 schema

The five layers and the chain they close, as a Mermaid class diagram
(renders on GitHub). Arrows are object properties or `rdfs:subClassOf`;
dotted arrows are annotation or mapping links.

```mermaid
classDiagram
    direction LR
    class HGNC_gene["HGNC gene (imported)"]
    class TasteReceptorGene["HTO:0000500 taste receptor gene"]
    class Quality["HTO:0000100 perceptual taste quality"]
    class TastantClaim["HTO:0000430 tastant taste claim"]
    class AbsenceClaim["HTO:0000432 tastant taste absence claim"]
    class ReceptorClaim["HTO:0000433 receptor ligand claim"]
    class ActivationClaim["HTO:0000434 receptor activation claim"]
    class InhibitionClaim["HTO:0000435 receptor inhibition claim"]
    class CompositionClaim["HTO:0000431 food composition claim"]
    class ProfileEntry["HTO:0000400 taste profile entry"]
    class Interaction["HTO:0000410 taste interaction (rule class)"]
    class Observation["observation (instance of a rule)"]
    class TasteClaim["HTO:0000440 taste claim"]
    class GroupResult["HTO:0000436 group result claim (threshold, intensity, status distribution)"]
    class Study["HTO:0000017 tasting session (a published study)"]
    class ChEBI["ChEBI chemical entity (imported)"]
    class Food["FoodOn food (imported) or local IRI"]
    class TasterGroup["HTO:0000220 taster group"]
    class Diplotype["HTO:0000015 TAS2R38 diplotype"]
    class Haplotype["HTO:0000028 TAS2R38 haplotype"]
    class TasterStatus["HTO:0000011 taster status"]
    class EvidenceType["HTO:0000240 evidence type"]
    class ECO["ECO evidence (imported)"]
    class Source["PMID / DOI IRI"]
    class PerceptAssertion["HTO:0000005 taste percept assertion"]
    class TastingEvent["HTO:0000001 tasting event"]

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
    TastingEvent --> PerceptAssertion : has output assertion
    PerceptAssertion --> Quality : asserts quality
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
