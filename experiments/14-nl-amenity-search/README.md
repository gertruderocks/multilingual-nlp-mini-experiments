# 14 · Dutch hotel search with required and excluded amenities

A hotel can advertise a lift even when it stops one floor below the room. A search for a room reachable by lift needs the room’s verified access status. For a request to exclude a feature, missing data still leaves the requirement unresolved.

I tested two search policies on 31 Dutch queries and 28 fictional listings. For the 20 supported requests with a verified match, the first result met the requirement on **16 of 20** queries with text ranking and **20 of 20** with a verified amenity filter. The filter passed the frozen release check on the tested phrases and clarification controls. It sent both clear paraphrases outside its grammar to clarification, so I would keep broader Dutch text entry in evaluation.

## What the traveller asked for

In the lift pair, adding *niet* (“not”) reverses the condition. Text ranking returned the same room first for both requests.

| Dutch request | English gloss | Text ranking, first result | Verified filter, first result |
| --- | --- | --- | --- |
| Hotel waar de kamers met de lift bereikbaar zijn | Hotel where the rooms can be reached by lift | E05 · Plataan, lift serves the floor | E05 · Plataan, lift serves the floor |
| Hotel waar de kamers niet met de lift bereikbaar zijn | Hotel where the rooms cannot be reached by lift | E05 · Plataan, lift serves the floor | E02 · Grachtenhof, one floor above the last lift stop |

The unfiltered list also included E01 in both cases. Its description mentions a lift but gives no floor coverage for that room. The filter excluded E01 for both requests. Here, lift access means the lift serves the room’s floor. Other aspects of accessibility are outside the fixture. [Listings and case labels](fixture.json) · [Per-query rankings](results.json)

## How I tested it

I used six small candidate cohorts covering balconies, private bathrooms, access to rooms by lift, whether dogs are allowed, and room air conditioning. Each test supplies a candidate cohort. The listing text and the structured amenity records are separate inputs, with an authored `yes`, `no`, or `unknown` for the feature under test. The listings are fictional and the Dutch wording was drafted with AI assistance. I froze the fixture, grammar, scoring code, and decision criteria before running the comparison. [Protocol](PROTOCOL.md)

1. **Text ranking** uses TF-IDF cosine similarity between the query and the Dutch listing name and description. It returns the top three from the supplied cohort.
2. **Verified amenity filter** uses the same scores and candidate cohort. A fixed phrase grammar extracts the requested feature and its polarity. The filter keeps up to three ranked listings with exactly that recorded status. It returns a separate no-verified-match action for an empty eligible set and asks for clarification when the whole query falls outside the grammar.

The fixture contains ten with/without pairs with verified matches on both sides, one pair where every room’s air-conditioning status is unknown, seven clarification controls, and two clear paraphrases outside the grammar. The scorer alone uses the frozen expected action and eligible listing IDs. [Grammar](grammar.json) · [Evaluator](run.py)

## Outcome by scenario

| Measure | Text ranking | Verified amenity filter |
| --- | ---: | ---: |
| Eligible first result on supported queries with matches | 16/20 | 20/20 |
| Eligible first result on both sides of each pair with matches | 6/10 | 10/10 |
| Supported queries with an incompatible known status among the displayed results | 20/22 | 0/22 |
| Supported queries with unknown status among the displayed results | 13/22 | 0/22 |
| Correct empty outcome when every listing’s status is unknown | 0/2 | 2/2 |
| Correct handling of clarification controls | 0/7 | 7/7 |
| Correct handling of clear paraphrases outside the grammar | 0/2 | 0/2 |

The wrong-status and unknown-status counts can overlap. With only two eligible listings per polarity, an unfiltered top three necessarily contains an ineligible listing. The first-place measures show four ranking misses independently of this constraint. On one out-of-grammar paraphrase, the baseline put an eligible room first and also showed ineligible rooms. Both paraphrases went to clarification with the filter. [Full report](results.json)

Two Dutch examples show the difference between safety and coverage. *Een balkon is niet nodig* (“a balcony is unnecessary”) waives a requirement. The evaluator treats the filter’s hold as correct because it prevents an automatic exclusion. *Ik wil geen balkon bij mijn kamer* (“I don’t want a balcony with my room”) explicitly excludes the feature. The same hold is a coverage failure on that query.

## Release decision

Use this fixture as a regression check for the tested phrases and amenity states. It separates three questions a search team can debug independently. Did the system understand the request? Did the room or property record verify the requested status? Did the returned listings meet the request? The result with all-unknown air conditioning shows the desired fallback. The system can say it found no **verified** match while leaving the underlying status open.

Before testing broader text entry, I would freeze fresh Dutch paraphrases that cover exclusions, waived requirements, and mixed constraints. I would test those with independently sourced inventory labels and compare alternative intent parsers under the same eligibility rule. The current pilot uses trusted synthetic metadata and supplied candidate pools. It leaves catalog quality, end-to-end retrieval, and traveller outcomes for separate evaluation.

## Related projects

| Reference | Relationship to this study |
| --- | --- |
| [HotelQuEST](https://github.com/amazon-science/hotel-quest-benchmark) · [Paper](https://aclanthology.org/2026.eacl-industry.16/) | Evaluates hotel search agents on 214 queries, including underspecified preferences and tool-call costs. This pilot isolates one Dutch eligibility decision within a fixed candidate set. |
| [ExcluIR](https://github.com/zwh-sdu/ExcluIR) · [NevIR](https://github.com/orionw/NevIR) | Evaluate retrieval under exclusion or negation. This pilot pairs opposite Dutch requests and distinguishes verified absence from missing catalog data. |
| [MTEB-NL](https://aclanthology.org/2026.findings-acl.1236/) | Compares Dutch embedding models on multiple tasks. This pilot exercises a search behavior that a team can specify as a release criterion. |

The distinction between ranking and eligibility also appears in Booking.com’s public Demand API documentation, which describes sorting and separate room and accommodation facility filters. The Dutch phrases, inventory, and eligibility rules here are independent test artifacts. [Demand API documentation](https://developers.booking.com/demand/docs/accommodations/filter-sorting)

[Reproduce the experiment](REPRODUCE.md)
