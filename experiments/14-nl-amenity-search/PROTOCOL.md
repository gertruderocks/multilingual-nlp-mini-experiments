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
