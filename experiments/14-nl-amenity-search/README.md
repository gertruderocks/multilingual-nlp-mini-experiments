# 14 · Dutch hotel search with required and excluded amenities

A hotel has an elevator. Does it reach the floor of the specific room a traveler sees? A listing that mentions an elevator can rank well on both “with elevator access” and “without elevator access.” If search also passes only its highest-ranked listings to the amenity filter, an eligible room can disappear before the check runs.

I built a replayable regression test for that decision using 31 Dutch queries and 28 fictional listings. Filtering only the top two lexical candidates left **3 of 20 requests empty even though verified matches existed**. A three-candidate shortlist restored eligible first results on all 20 and retained **24 of 40 eligible results**. First-result accuracy alone missed that loss of choice.

## One word changes which room qualifies

Adding *niet* (“not”) reverses the elevator requirement. The original text ranker returned the same room first for both queries.

| Dutch request | English gloss | Text ranking, first result | Filter across the full cohort, first result |
| --- | --- | --- | --- |
| `Hotel waar de kamers met de lift bereikbaar zijn` | Hotel where the rooms can be reached by elevator | E05 · Elevator serves the room’s floor | E05 · Elevator serves the room’s floor |
| `Hotel waar de kamers niet met de lift bereikbaar zijn` | Hotel where the rooms cannot be reached by elevator | E05 · Elevator serves the room’s floor | E02 · Room is one floor above the last elevator stop |

The Dutch queries use the word `lift`. The catalog and parser use the amenity ID `elevator`. The parser matches the full normalized phrases in the table. [Test fixture](fixture.json) · [Phrase grammar](grammar.json)

For the second query, the first two lexical results were E05 and E01. E05 fails the requested exclusion. E01 advertises an elevator and has unknown coverage for the room’s floor. E02 ranked third, so a filter applied to the first two candidates would return an empty list. In this fixture, elevator access means the elevator serves the room’s floor. [Listings and query labels](fixture.json) · [Per-query rankings](results.json)

## Frozen pilot

I used six candidate cohorts covering balconies, private bathrooms, access to rooms by elevator, whether dogs are allowed, and room air conditioning. Each query receives a candidate cohort. Listing names and descriptions are ranking inputs. Separate structured catalog fields record `yes`, `no`, or `unknown` at the applicable room or property scope. The listings are fictional, and I drafted the Dutch text with AI assistance. I froze the fixture, grammar, and scoring criteria before the pilot. [Protocol](PROTOCOL.md) · [Fixture](fixture.json)

- **Text ranking** returns the three highest TF-IDF cosine scores for the raw query and listing text.
- **Verified amenity filter** uses a fixed grammar to interpret the entire query. It restricts the results to the requested recorded status, then keeps up to three, in the same lexical order. It returns no verified match after an empty check of the full supplied cohort. A query outside the grammar prompts clarification.

The scorer checks the action and eligible listing IDs against frozen labels. It uses the same authored inventory as the filter’s source of truth, so this is a test of enforcement with trusted data. Catalog accuracy would require independently sourced labels. [Evaluator](run.py) · [Grammar](grammar.json)

| Measure | Text ranking | Verified amenity filter |
| --- | ---: | ---: |
| Eligible first result on supported requests with matches | 16/20 | 20/20 |
| Eligible first on both sides of each opposite-request pair with matches | 6/10 | 10/10 |
| Correct empty outcome when all listings have unknown status | 0/2 | 2/2 |
| Correct handling of clarification controls | 0/7 | 7/7 |
| Clear paraphrases resolved with an eligible-only result list | 0/2 | 0/2 |

The four first-result misses affected four different pairs. In the displayed lists, text ranking showed an incompatible known status on 20 of 22 supported requests and an unknown status on 13 of 22. The filter showed neither. Those counts can overlap. Each polarity has at most two eligible listings, which means an unfiltered list of three must include an ineligible result. The first-result and paired measures give a fairer comparison of the ranking behavior. [Frozen results](results.json)

## Follow-up audit · Eligibility before the cutoff

After the pilot, I held the query, parser, ranking, and eligibility rule fixed across all 22 supported requests. I varied only how many lexical candidates reached the filter. Each policy could show up to three results, and the eligible-result count sums the verified listing choices across all 20 requests with matches. [Audit protocol](PROTOCOL.md#post-run-audit--where-to-apply-the-filter)

| Candidates sent to the filter | Empty despite a verified match | Eligible first on both sides of a pair | Eligible results retained |
| --- | ---: | ---: | ---: |
| First 1 | 4/20 | 6/10 | 16/40 |
| First 2 | 3/20 | 7/10 | 19/40 |
| First 3 | 0/20 | 10/10 | 24/40 |
| First 4 | 0/20 | 10/10 | 34/40 |
| Full cohort (3 or 5) | 0/20 | 10/10 | 40/40 |

Every shortlist depth excluded incompatible and unknown listings. For the elevator exclusion, the first three candidates recover E02 while omitting E04, a second verified match at rank five. The two requests in the all-unknown air-conditioning cohort show the other side of the decision. Checking two of the three candidates establishes that the shortlist has no verified match. Checking all three establishes that the full cohort has no verified match. These are cutoff effects in a fixed fixture, so a larger search system would need its own coverage and latency evaluation. [Shortlist audit results](shortlist-audit-results.json) · [Audit code](audit_shortlist.py)

## When the query itself is unresolved

| Dutch request | English gloss | Expected behavior | Prototype behavior |
| --- | --- | --- | --- |
| *Een balkon is niet nodig* | A balcony isn’t necessary | Leave the balcony unconstrained | Asks for clarification and applies no filter |
| *Ik wil geen balkon bij mijn kamer* | I don’t want a balcony with my room | Require confirmed absence | Asks for clarification and leaves the request unresolved |

On the first query the hold protects against adding a restriction the traveler waived. On the second it is a coverage failure. The other clear paraphrase, *Een eigen badkamer is verplicht* (“A private bathroom is required”), also went unresolved. These are two authored coverage probes. They show where this phrase grammar needs work and offer no estimate of how often Dutch travelers use unseen wording. [Cases Q07, R01, and R02](fixture.json)

## Release decision

Keep the tested phrases and catalog states as a regression fixture. Apply required and excluded amenity checks before imposing a hard candidate cutoff. Where the service can only filter a shortlist, continue the search or report that the checked shortlist had no verified result. An empty shortlist and an exhausted scope justify different messages.

For wider Dutch free text, I would freeze new paraphrases and mixed constraints before comparing parsers. I would also add independent room and property labels and test stale or wrong-scope records. Catalog accuracy, search latency, and traveler outcomes each require separate evidence. [Reproduce the results](REPRODUCE.md)

## How this relates to public work

| Project | What it evaluates and where this study fits |
| --- | --- |
| [HotelQuEST](https://github.com/amazon-science/hotel-quest-benchmark) · [Paper](https://aclanthology.org/2026.eacl-industry.16/) | Tests 214 hotel search queries with clarification and efficiency measures. This study isolates Dutch amenity polarity and candidate cutoff behavior under a fixed catalog. |
| [ExcluIR](https://github.com/zwh-sdu/ExcluIR) · [NevIR](https://github.com/orionw/NevIR) | Test retrieval with explicit exclusion or negation. Here the pass criterion also requires respect for unknown inventory and the right action when the eligible set is empty. |
| [MTEB-NL](https://github.com/nikolay-banar/mteb-nl-dev) · [Paper](https://aclanthology.org/2026.findings-acl.1236/) | Benchmarks Dutch embeddings across tasks. This study evaluates a single search behavior with a case-level release decision. |
| [HAKARI-Bench](https://github.com/hakari-bench/hakari-bench) · [NanoMuPLeR](https://hakari-bench-leaderboard.hf.space/docs/benchmark-tasks/NanoMuPLeR) | NanoMuPLeR has parallel Dutch and Finnish legal retrieval tasks, among other languages. Study 14 uses Dutch only and measures verified eligibility in travel search. |

Booking.com’s public Demand API documents separate room and accommodation facility filters and distinguishes filtering from sorting. Vespa documents ways to apply filters in approximate retrieval before or after candidate selection. Study 14 uses its own fictional inventory and exact lexical ranking to check a related pipeline decision. [Booking.com Demand API](https://developers.booking.com/demand/docs/accommodations/filter-sorting) · [Vespa documentation](https://github.com/vespa-engine/documentation/blob/master/en/querying/nearest-neighbor-search-guide.md)

This case study covers **room eligibility before booking**. Two companion studies cover **which rental policy applies** and **whether localized evidence supports the rule for the requested charge** after booking, with both Dutch and Finnish inputs. [13 · Finding the right car rental policy in Dutch and Finnish](../13-nl-fi-rental-policy/README.md) · [13.1 · Rental payment or deposit](../13-nl-fi-rental-policy/clause-check/README.md)
