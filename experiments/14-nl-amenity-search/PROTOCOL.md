# Study 14 protocol · Required and excluded hotel amenities in Dutch

## Decision

Can a hotel search distinguish a required amenity from an excluded amenity, then avoid recommending rooms whose status is unknown? Compare text ranking alone with a finite Dutch query grammar and a filter for confirmed inventory status. Hold the listing cohort and scoring function fixed.

## Freeze cases, queries, and catalog

Use original fictional listings and AI-assisted Dutch wording. Organize cases around balcony, private bathroom, elevator access to rooms, dog policy, and air conditioning. Keep room amenities, access to rooms, and property dog rules at their stated scope. For each requested feature, the supplied inventory records `yes`, `no`, or `unknown`. The values are authored test data. They are not inferred from the listing text during the run.

Include paired positive and negative requests, with a confirmed match for both where available. Include requests in an unknown-only cohort, deliberately out-of-scope queries, and clear paraphrases that the grammar does not support. An optional feature is different from a prohibited feature. Freeze each case’s intended action, feature and polarity when applicable, and full eligible listing IDs before scoring. The search receives the typed query and the supplied listing cohort. The expected labels are used in scoring. [Fixture](fixture.json)

## Policies

Use the same TF-IDF lexical scores on listing names and descriptions and a fixed listing ID tie break. Return up to three ranked results.

| Policy | Retrieval behavior |
| --- | --- |
| Text ranking | Rank all listings in the supplied cohort from the raw Dutch query. |
| Verified amenity filter | Parse the entire normalized query using the frozen phrase grammar. Ask for clarification outside the grammar. On a recognized request, keep only listings whose recorded status matches the requested polarity and rank those listings using the same scores. Return a distinct no-verified-match action when none qualify. |

The grammar normalizes case, Unicode, whitespace, and outer sentence punctuation. Its phrase list defines single-feature requests. It has no substring fallback for unhandled qualifiers or compound requests. A known-no value is required to satisfy a negative request. Unknown metadata is insufficient for both polarities. [Frozen grammar](grammar.json) · [Evaluator](run.py)

## Scores and decision

- Score exact amenity and polarity jointly, separately from retrieval. Report correct clarification on the unsupported inputs and holds for clear paraphrases as coverage failures.
- On valid requests with known inventory, report eligible first results and how often both sides of a pair rank eligible listings first. A strict successful answer has an eligible first result and only eligible displayed results. Report incompatible known results and unknown-status results separately across the first three. The cohorts with verified matches have only two eligible listings per polarity, so the unfiltered top three necessarily includes an ineligible listing. Use first-place eligibility to compare ranking without that structural constraint.
- On recognized requests with no verified matches, check that the filter returns the no-verified-match action and an empty list. The outcome describes verification on the supplied inventory.
- For the supported-grammar release check, require all exact supported queries to parse correctly and return eligible results when available, zero incompatible or unknown inventory results on supported requests, correct no-verified-match outcomes, and no automatic filter on any ambiguous or unsupported control. Treat the separate clear-paraphrase cases as a coverage check for a broader Dutch trial.

This pilot tests a narrow grammar and eligibility enforcement on trusted synthetic records. Broader Dutch language performance, catalog accuracy, and effect on traveller behavior require different evidence.

## Post-run audit · Where to apply the filter

The original result depends on applying the strict filter to the complete supplied cohort. Test what changes if a search service sends only an unfiltered shortlist to the same filter. This is an exploratory audit added after inspecting the frozen pilot. It reuses all 22 supported requests, the same catalogue and expected eligible IDs, the same phrase grammar, and the same ranking. The two clear paraphrases and seven clarification controls are outside this audit because it asks what happens after the parser resolves a supported request.

Compare the first 1, 2, 3, 4, and 5 lexical candidates with the full supplied cohort. Apply the same eligibility rule to the available candidates and return at most three. Label an empty filtered shortlist as incomplete when it has unseen candidates. Reserve no verified match for an empty filtered set after examining the complete supplied cohort. The audit measures result loss at these cutoffs and leaves runtime and total search coverage unmeasured.

For the 20 queries with matches, report empty results, first-result eligibility, how many verified listing slots survive (40 possible across the queries), and how often both sides of a pair still have an eligible first result. Report incompatible and unknown exposures on all 22. An empty result is a false empty if the supplied cohort has a verified match beyond the retained candidates. Nested depths are sensitivity checks on one fixture, so they are unsuitable for choosing a universal cutoff.
