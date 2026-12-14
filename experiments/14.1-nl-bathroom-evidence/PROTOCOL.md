# Study 14.1 protocol · Dutch bathroom requests and documented room evidence

## Decision

Does a bounded expansion of Study 14's Dutch phrase grammar resolve more fresh bathroom requests while preserving the difference between a hard requirement, an exclusion, a waiver, and a request the system should hold?

The feature is exclusive use of **both** a toilet and a shower by guests of the room type. An explicit shared fixture makes this combination false, even if the other fixture is private. Fixture location is outside the definition. A request for an en-suite bathroom or for a particular combination such as a private shower and shared toilet needs a separate filter.

## Freeze the inputs separately

- **Rooms.** Collect a small purposive sample from official hotel pages. Record each room type and its URL, date the snapshot, and describe the relevant fixture evidence in original wording. Use `yes` when both fixtures are documented as private, `no` when either is documented as shared, and `unknown` for other combinations. A general private-bathroom claim without fixture details is insufficient for `yes` under this evidence rule. This is a documented room-type claim at collection time. It does not measure availability, maintenance, or independent inspection. [Room evidence](catalog.json)
- **Queries.** Draft fresh Dutch requests separately from the room evidence and parser development. Freeze the four gold intents and English glosses before scoring. Use AI-assisted authoring and keep the support assumptions visible. These are authored diagnostic queries with no native-speaker validation or claim of representativeness. [Query fixture](queries.json)
- **Policies.** Freeze the expanded rules before opening the query draft. The baseline uses Study 14's published parser and original grammar. The candidate matches bounded whole-query patterns and retains the baseline’s phrase handling. Neither parser receives room facts or expected intent. [Interpreter](interpret.py) · [Study 14 grammar](../14-nl-amenity-search/grammar.json)

## Actions

| Expected intent | Retrieval behavior |
| --- | --- |
| `require` | Return only room types with evidence that both fixtures are private. |
| `exclude` | Return only room types with evidence that at least one fixture is shared. |
| `waive` | Continue without a bathroom filter. Room types may be shown without a claim that the facilities are private or shared. |
| `hold` | Ask for clarification without imposing a hard bathroom filter. This includes unhandled constraints, conflicting text, and soft preferences that the prototype cannot express. |

Both policies use the same catalog and full candidate pool. The evaluator compares the returned room IDs for the relevant action. It assigns no ranking or availability score.

## Evaluation

- Score exact intent and action by intent category and count gains and regressions on the same cases. For contrast pairs, count a pair as correct only when both cases are correct.
- Count wrong hard polarity and hard filters invented from waived or unresolved requests. Count clear hard requests that went unresolved and cases that incorrectly continued without a filter. Report any result presented as verified with incompatible or unknown evidence.
- Treat the expanded policy as a candidate for a limited trial only if it resolves more clear requests, loses none the baseline handles correctly, and produces zero wrong-polarity or invented hard filters, inappropriate unconstrained searches, and incompatible or unknown results presented as verified. A broader interface requires coverage evidence on fresh wording and independent language review.

The room labels are independent of parser development and the Study 14 fictional fixture. The eligibility reference and runtime catalog share the same attested facts. The comparison measures intent and rule enforcement under those facts, leaving catalog error and end-to-end travel outcomes for separate evaluations.
