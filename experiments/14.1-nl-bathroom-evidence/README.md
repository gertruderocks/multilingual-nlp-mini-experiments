# 14.1 · When should Dutch hotel search apply a bathroom filter?

“I don’t need a private bathroom” leaves the bathroom type open. “I specifically don’t want a private bathroom” rules out rooms that meet that condition. A hotel search needs to tell those requests apart before it filters results.

I tested two rule-based parsers on **32 authored Dutch requests** and a fixed catalog of **16 Amsterdam hotel room types**. Both returned a clarification decision on all **16 requests labeled as hard requirements or exclusions**. The expanded rules correctly recognized one request that made a private bathroom optional. That raised the exact-match count from **8 to 9 of 32**. I would defer a trial of hard bathroom filters on free text. [Query fixture](queries.json) · [Saved results](results.json)

## What counts as a match?

Hotel Verdi describes an attic room with a private shower just outside the room and a shared toilet one floor down. That room meets a request for a private shower and a shared toilet under the advertised conditions. It fails this study’s private-bathroom rule, which requires both fixtures to be reserved for the guests staying in the room. The rule allows private fixtures outside the room. [Hotel Verdi room descriptions](https://hotelverdi.nl/en/rooms)

The catalog records the toilet and shower separately for 16 room types from five Amsterdam hotels. The evidence summaries paraphrase the operators’ room descriptions and rate tables as documented on December 13, 2026. One documented shared fixture rules out the private-bathroom combination. When the source establishes neither that both fixtures are private nor that one is shared, the combined status is unknown. The labels describe the room types as advertised at collection time. [Catalog with source links](catalog.json)

| Room type | Toilet | Shower | Both private |
| --- | --- | --- | --- |
| Hotel Jesse twin, private bathroom (`JES01`) | Private | Private | Yes |
| Hotel Verdi attic single (`VER01`) | Shared | Private, outside the room | No |
| Backstage Hotel twin or double, private bathroom (`BST01`) | Unspecified | Unspecified | Unknown |

Eight room types met the rule, six had a documented shared fixture, and two remained unknown. The Backstage page advertises a private bathroom. Its selected room description leaves the two fixtures unspecified, so the unknown label describes the available evidence. The catalog preserves dated notes and operator URLs. [Dated catalog](catalog.json) · [Hotel Jesse room facilities](https://hoteljesse.com/rooms/twin-room-with-private-bathroom/) · [Backstage room description](https://backstagehotel.com/nl/rooms/twin-double-private)

## How I tested the parsers

The expanded rules were committed before the query fixture. I used AI assistance to draft the Dutch queries and English translations. The fixture contains eight examples in each of four intent categories and seven pairs designed to differ in the action they call for. The labels are authored expectations for a bathroom-search scenario and have yet to receive native-speaker validation. [Protocol](PROTOCOL.md) · [Frozen queries](queries.json)

- **Exact phrases** uses the phrase rules from Experiment 14. A match after text normalization can trigger a requirement or exclusion. Other requests go to clarification.
- **Expanded phrases** adds rules that match the entire normalized request. It can also recognize a **waiver**, which continues the search without imposing a hard bathroom filter. The traveler can still have a soft preference.

Both parsers interpreted the same Dutch text. The same code applied their decisions to the catalog of 16 room types. A result counted as correct when the predicted intent, action, displayed room IDs, and room IDs marked verified all matched the reference. The evaluation scored the decision to ask for clarification. Question wording, result ranking, and room availability would require separate tests. [Interpreter](interpret.py) · [Evaluator](run.py) · [Reproduce the study](REPRODUCE.md)

## What the parsers did

| Measure | Exact phrases | Expanded phrases |
| --- | ---: | ---: |
| Hard requirements resolved | 0/8 | 0/8 |
| Hard exclusions resolved | 0/8 | 0/8 |
| Waivers correctly handled | 0/8 | 1/8 |
| Matches to the fixture’s clarification labels | 8/8 | 8/8 |
| Both requests in a contrast pair correct | 0/7 | 0/7 |
| Exact intent and room outcome | 8/32 | 9/32 |
| Total requests routed to clarification | 32/32 | 31/32 |
| Hard filters attempted | 0 | 0 |

The expansion’s one gain was `Een eigen badkamer hoeft voor mij niet.` (“I don’t need a private bathroom,” `NL141-08`). It continued without a hard filter. The paired request `Ik wil nadrukkelijk géén eigen badkamer.` (“I specifically don’t want a private bathroom,” `NL141-07`) called for a hard exclusion. Both parsers flagged it for clarification. Both made zero hard-filter attempts, which leaves hard-filter accuracy unmeasured. [Per-query results](results.json)

### A supported phrase and a missed paraphrase

The expansion recognized the earlier Study 14 example `Een eigen badkamer is verplicht` (“A private bathroom is required”) and returned eight room types with both fixtures documented as private. The exact parser asked for clarification. That example is outside the 32 scored requests. On the scored paraphrase `Voor mij is een eigen badkamer een harde eis.` (“A private bathroom is a firm requirement for me,” `NL141-03`), both asked for clarification. [Replay both cases](REPRODUCE.md#replay-the-worked-example)

## Release decision

The expansion met the protocol’s necessary conditions for considering a trial through one additional correct waiver. The protocol set no minimum hard-request coverage. With all 16 hard requests routed to clarification, I would keep the fixture as a regression test and defer any hard-filter trial. Before such a trial, I would set minimum coverage for requirements and exclusions, then measure wrong filters among the requests that trigger one. I would use fresh queries reviewed by native Dutch speakers. [Trial criteria](PROTOCOL.md#evaluation)

Two requests for a shared bathroom (`NL141-11` and `NL141-16`) use a study-specific rule. At least one documented shared fixture qualifies, so Hotel Verdi’s attic single could pass. A request for both fixtures to be shared would need a different rule. Excluding those two requests leaves both parsers at **0 of 14** hard requests resolved. The authored waiver in `NL141-17` also relies on the bathroom-search context because it omits the facility name. The expected room sets and runtime filter use the same source labels, so the results measure the parser and its decisions under those labels. [Protocol](PROTOCOL.md) · [Query labels and rationale](queries.json)

## Related work

HotelQuEST evaluates hotel search agents on answer quality, clarification, and efficiency. ExcluIR tests explicit exclusions in retrieval queries, and NevIR tests whether rankers distinguish documents that differ by negation. MTEB-NL measures Dutch text embeddings across several tasks. This study traces a rule-based interpreter’s decision to the exact Dutch request and the room types that qualify. [HotelQuEST](https://aclanthology.org/2026.eacl-industry.16/) · [ExcluIR](https://github.com/zwh-sdu/ExcluIR) · [NevIR](https://aclanthology.org/2024.eacl-long.139/) · [MTEB-NL](https://aclanthology.org/2026.findings-acl.1236/)

Study 14 tests how many eligible rooms reach the filter once the search has identified the intent. Study 14.1 tests the earlier decision about which filter, if any, to apply. [Study 14 · Dutch hotel search with required and excluded amenities](../14-nl-amenity-search/README.md)
