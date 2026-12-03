# TasteO schema proposal

**Review draft · 3 December 2026**

TasteO should define the domain classes and reuse SULO’s primary relations directly. In the tasting graph, use **PRO** to specify how a person and a sample participate, and **SOLID** to represent each reported or measured value. The proposal removes the parallel TasteO relations in the earlier design. Older exports can be read through migration or query adapters.

## Tasting, experience and report

```mermaid
flowchart TD
    Session["Tasting session"] -->|hasDirectPart| Event["Tasting event"]
    Session -->|hasDirectPart| Reporting["Taste reporting event"]
    Event -->|precedes| Reporting
    Event -->|hasParticipant| TasterRole["Taster role"]
    Event -->|hasParticipant| SampleRole["Stimulus role"]
    TasterRole -->|isFeatureOf| Person["Taster"]
    SampleRole -->|isFeatureOf| Sample["Food sample"]
    Event -->|hasDirectPart| Episode["Oral sensory experience"]
    Reporting -->|hasParticipant| Report["Taste percept report"]
    Report -->|refersTo| Episode
    Report -->|hasDirectPart| Rating["Intensity rating"]
    Report -->|refersTo| Descriptor["Taste descriptor"]
    Rating -->|refersTo| Scale["Scale specification"]
```

All edge labels in the diagram are SULO predicates. Direct participation by the person and sample follows from `hasParticipant` followed by `isFeatureOf`. The role instances identify *how* each object participates and are scoped to one tasting. SPARQL can follow the two asserted edges even when the endpoint performs no inference. [SULO 0.2.14](https://w3id.org/sulo/sulo-0.2.14.ttl) · [SULO paper, PRO and SOLID patterns](https://ceur-ws.org/Vol-4176/foust-7.pdf)

| TasteO construct | SULO parent | Canonical representation |
|---|---|---|
| Tasting session | `Process` | Session `hasDirectPart` the tasting event and the taste reporting event |
| Tasting event and oral sensory experience | `Process` | Tasting event `hasDirectPart` the oral sensory experience and `precedes` the taste reporting event |
| Taste reporting event | `Process` | Process in which one or more taste percept reports about a preceding tasting are recorded. It `hasParticipant` each report directly |
| Taster role and stimulus role | `Role` | Event `hasParticipant` each typed role, and role `isFeatureOf` its person or sample |
| Food sample | `SpatialObject` | Type the material sample with the stimulus class and, when supported by the manifest, its FoodOn class |
| Perceptual taste quality | `Quality` | Experience `hasFeature` a quality instance when the data independently assert its presence |
| Taste percept report and taste descriptor | `InformationObject` | Report `refersTo` the experience and the descriptor individual. The descriptor individual shares the lexicon class IRI through deliberate OWL 2 punning |
| Intensity rating and scale specification | `InformationObject` | Report `hasDirectPart` the rating. Rating `refersTo` the scale and has one `hasValue` literal |
| Hedonic rating | `InformationObject` | Rating `refersTo` the tasting event and the hedonic scale. The sample is obtained through the event’s stimulus role |

The sample is material. The experience is a process. The report and rating are information objects. A rating of `0.0` is a recorded value for the descriptor the taster was asked about. Even a positive score remains a source report unless the data explicitly assert a quality instance. The sample can be typed directly with a FoodOn class when its identity supports that classification.

For each lexicon term used in a report, the ontology declares the IRI as both an OWL class and a named individual of type `DescriptorCode`. For example, as a class, Bitterness classifies experienced bitterness qualities. As an individual, the same IRI identifies the category named in a report. OWL 2 DL treats those uses independently. In SPARQL, the shared IRI joins directly to the class label and hierarchy. A report of bitterness, including a zero score, therefore records the descriptor and score independently of any assertion about a quality of the episode. [OWL 2 Primer, Section 9](https://www.w3.org/TR/owl2-primer/#OWL_2_DL_and_OWL_2_Full)

The tasting event is the process of orally sampling the stimulus and includes the oral sensory experience. The subsequent taste reporting event records the response. Both events are direct parts of the same session. The report participates in the reporting process and refers to the episode it describes. The rating is part of the report. Following these links lets a query distinguish when the experience occurred from when it was reported, even if the source gives only their order.

## Remaining tasting fields

| Field | Proposed representation |
|---|---|
| Sample order | A typed order datum `refersTo` the event and has one positive-integer `hasValue`. It is the order for that taster in that session. |
| Minutes since opening | A typed `Duration` datum `refersTo` the event, has a nonnegative decimal `hasValue`, and `hasDirectPart` a `sulo:Unit` instance typed as UO minute. The recorded interval starts at opening, as specified by the current sheet column. |
| PROP status | A typed assessment datum `refersTo` the taster and session and carries the reported category as a code. A person’s sensitivity trait can separately be asserted with `hasFeature` when that is the intended claim. |
| Smoking and recent smell loss | Typed confounder records `refersTo` the taster and session. The smell-loss field records the reported symptom. A diagnosed respiratory infection requires separate evidence. |
| Aftertaste | A report `refersTo` the experience, the punned aftertaste descriptor and the existing finish-phase individual. It `hasDirectPart` an aftertaste presence datum with a boolean `hasValue` for an explicit yes or no. A blank answer produces no presence datum. The current CQ06 keeps selecting positive aftertaste reports. |
| Scale bounds, if represented explicitly | A scale `hasDirectPart` separate minimum and maximum data, each typed and with one `hasValue`. The scale itself specifies the anchors and admissible values. |
| Blinding and collection date, when supplied | A blinding datum `refersTo` the event and carries one boolean. A date-only datum `refersTo` the session and preserves the date’s precision. Use `atTime` with a SULO instant or interval when the source supplies the corresponding temporal information. |

The canonical exporter uses `sulo:hasParticipant`, `sulo:isFeatureOf`, `sulo:hasFeature`, `sulo:hasDirectPart`, `sulo:precedes`, `sulo:refersTo` and `sulo:hasValue` alongside standard RDF typing and annotations. Existing shortcuts such as `has taster`, `has stimulus`, `has output assertion`, `has oral sensory experience`, `reports on sensory experience`, `has intensity rating`, `on scale`, `reported taste descriptor` and `rating value` can be read by compatibility queries. New exports assert the SULO paths once. [Example input sheets](https://github.com/sunchang0124/human_taste_ontology/tree/941a75a/data/raw)

## Worked example

This synthetic excerpt represents a taster who rated bitterness at zero and liking at six for a sample, tasted first, five minutes after opening. Existing class identifiers are shown in the modelling branch’s namespace. `review:` marks proposed classes for which this draft assigns no public IDs. The release namespace follows Chang’s integration branch.

```turtle
@prefix sulo: <https://w3id.org/sulo/> .
@prefix hto: <https://w3id.org/tasteo/HTO_> .
@prefix obo: <http://purl.obolibrary.org/obo/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix review: <https://example.org/tasteo/schema/> .
@prefix ex: <https://example.org/tasteo/data/> .

review:DescriptorCode a owl:Class ; rdfs:subClassOf sulo:InformationObject .
review:SampleOrderDatum a owl:Class ; rdfs:subClassOf sulo:InformationObject .
review:OpeningToTastingDuration a owl:Class ; rdfs:subClassOf sulo:Duration .
review:TasteReportingEvent a owl:Class ; rdfs:subClassOf sulo:Process .

hto:0000114 a owl:Class, owl:NamedIndividual, review:DescriptorCode .

ex:session a hto:0000017 ; sulo:hasDirectPart ex:tasting, ex:reporting .
ex:tasting a hto:0000001 ;
    sulo:hasParticipant ex:tasterRole, ex:stimulusRole ;
    sulo:hasDirectPart ex:experience ;
    sulo:precedes ex:reporting .
ex:reporting a review:TasteReportingEvent ;
    sulo:hasParticipant ex:report .
ex:tasterRole a hto:0000002 ; sulo:isFeatureOf ex:person .
ex:stimulusRole a hto:0000041 ; sulo:isFeatureOf ex:sample .
ex:person a sulo:SpatialObject .
ex:sample a hto:0000003, obo:FOODON_00003555 .
ex:experience a hto:0000040 .

ex:report a hto:0000005 ;
    sulo:refersTo ex:experience, hto:0000114 ;
    sulo:hasDirectPart ex:intensity .
ex:intensity a hto:0000006 ;
    sulo:refersTo ex:intensityScale ; sulo:hasValue 0.0 .
ex:intensityScale a hto:0000300 .
ex:liking a hto:0000007 ;
    sulo:refersTo ex:tasting, ex:hedonicScale ; sulo:hasValue 6.0 .
ex:hedonicScale a hto:0000302 .

ex:order a review:SampleOrderDatum ;
    sulo:refersTo ex:tasting ; sulo:hasValue "1"^^xsd:positiveInteger .
ex:elapsed a review:OpeningToTastingDuration ;
    sulo:refersTo ex:tasting ; sulo:hasValue 5.0 ; sulo:hasDirectPart ex:minute .
ex:minute a sulo:Unit, obo:UO_0000031 .
```

The worked example passed OWL 2 DL profile validation and HermiT reasoning against the local SULO-aligned build. HermiT inferred participation by both the person and the sample in the tasting event. A SPARQL query over the asserted graph followed the session’s two ordered events and the report’s participation, then used the punned descriptor IRI to retrieve the Bitterness label and zero score. These checks cover the worked example. The full converter and query regression checks below are release criteria for the implementation.

## Published evidence graphs

Apply the same approach in a follow-on change. Keep the claim itself as a typed information object, and use typed components to distinguish the compound, receptor target, result and statistic where the claim needs those distinctions. For example, a receptor activation claim can `hasDirectPart` a tested-compound reference, a receptor-target reference and a potency datum. The reference components can `refersTo` identified individuals or carry external vocabulary codes through `hasValue` when the source supplies class IDs. Potency has its own literal and unit, and the claim keeps its existing provenance link. A gene identifier can identify a reported gene or proxy. A claim of protein activation requires a protein target supported by the source.

Test this pattern on one receptor claim and one group-result claim before migrating the published-evidence graphs. Their current queries, converters and SHACL shapes use the local properties. This draft proposes the tasting graph as the first implementation and leaves the claim migration for its own review. [TasteO schema and competency queries](https://github.com/sunchang0124/human_taste_ontology/tree/941a75a)

## Implementation and release checks

1. **OWL.** Validate OWL 2 DL and run HermiT over the built ontology and the ontology joined to the regenerated tasting example. Confirm the role-chain entailments for the person and sample, plus the absence of unsatisfiable TasteO classes. Use class axioms for meaning and SHACL for counting the asserted role edges. SULO’s `hasParticipant` is the head of a property chain.
2. **Data.** Validate one taster role and one stimulus role with typed bearers per row-derived tasting event, one episode per tasting event, and exactly one typed numeric value and scale per rating. Check that each report participates in a taste reporting event, that its referenced episode belongs to a tasting that precedes that reporting event, and that both events are direct parts of the same session. Check scale-specific ranges, positive integral order and the duration’s unit. Include separate tests for zero, explicit no and missing. Reject legacy predicate assertions in the exporter’s asserted graph.
3. **Intentional punning.** Revise the existing punning checks to permit only an explicit set of TasteO lexicon terms. Require each allowed IRI to be declared a class and a named individual typed `DescriptorCode`. Validate report references against those declarations. Test that a punned descriptor preserves both uses in the OWL release and after round-tripping its OWL-capable serializations. Check what the OBO and OBO Graphs exports retain, and document any representation loss.
4. **Queries.** Compare CQ01, CQ02, CQ03, CQ06 and CQ07 against the existing fixture. Compare row counts, grouping keys and numeric results. Preserve positive-aftertaste results, and expect any corrected confounder label to change with the corrected meaning. Test the direct join from descriptor to lexicon class and the compatibility paths with old exports. Check for double counting when both representations are present. Re-run all 24 competency queries and the evidence-graph SHACL suite before release.
5. **Integration.** Rebase after Chang’s namespace decision lands. Use the resulting scheme consistently in the ontology, descriptor references, queries and shapes. Check the agreed public ontology, version and sample term IRIs against the deployed redirects when those are available. Review the tasting model in a separate PR before planning the evidence-graph migration.

**Decisions for review.** Confirm the difference between a reported PROP status and an asserted trait, and the first implementation’s tasting-only scope. Chang can then review the proposed classes, the lexicon terms used as descriptors and the release boundary before any new term IDs are assigned.
