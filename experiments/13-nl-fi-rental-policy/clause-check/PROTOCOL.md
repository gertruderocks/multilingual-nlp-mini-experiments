# Study 13.1 protocol · Rental payment and security deposit

## Decision

Can a support system select the right clause after matching a verified reservation, and can it withhold a decision when the Dutch or Finnish text fails to support it? Study 13 had a unique policy per complete five-field key and treated the label on the card as the decision. This follow-up holds the booking key fixed and gives it two distinct purposes. [Study 13](../README.md)

## Freeze the corpus and labels

Use new fictional keys and policy text. Each key consists of supplier, branch, rate, payment stage, and payment method. Each has one rental-payment clause and one security-deposit clause. Give each case a Dutch and a Finnish question, the same complete key, and one prescribed clause ID. Include pairs whose canonical decisions agree so that selecting the wrong clause can still appear to give the right answer.

For each clause, freeze its canonical decision and each language’s text. Author evaluation labels for `supports`, `contradicts`, and `missing` with notes about each text. Include explicit wording, intentionally contradictory language versions, a missing permission statement, and valid supporting paraphrases outside the guard’s fixed grammar. Freeze the fixture, grammar, and metrics before scoring. The policies receive the question and key. Clause text, purpose, and canonical decisions are runtime data. Expected IDs and localized support labels are scoring data. [Frozen cases and evidence](fixture.json)

## Compare policies

Retrieve the same two candidates by exact match on all five key fields. Use Study 13’s per-language TF-IDF scorer with the same index and candidate pool for both ranked policies. Within one key, the candidate metadata bonuses are equal, so the text score determines rank. Break ties by clause ID. [Runner](evaluate_clauses.py)

| Policy | What it does |
| --- | --- |
| Exact key only | Route the unresolved question to review when the key has two clauses. |
| Rank within exact key | Select a clause by text score and return its canonical decision. |
| Rank and check localized evidence | Select the same clause. Return its canonical decision and quote only when an exact supported sentence for that clause’s purpose matches it. Route a contradiction, conflict, or unrecognized sentence to review. |

The guard uses the fixed complete-sentence patterns in the evaluator. It matches the clause’s own purpose, with normalization for case, Unicode, and whitespace. A clear permit and deny in the same text produce a conflict. Unknown wording leaves the decision unverified. The grammar does not infer the question’s intended purpose or evaluate unrestricted paraphrases.

## Scoring and decision

- Report exact clause selection on each language variant. An answer with the right disposition and wrong clause remains a selection error.
- Count correct answers on the supported questions and questions with contradictory or missing local text routed to review. Count answers issued from a selected clause whose local text is contradictory or missing. Separately count answers from the wrong clause.
- Count unnecessary review on questions whose intended localized clause supports its canonical decision. Report cases handled appropriately in **both** languages. Appropriate handling means the expected clause and correct action, which may differ by language on a stale translation.
- For further automated use on this constructed fixture, require zero wrong-clause answers, zero unsupported answers, and correct answers for all supported language variants. A zero-risk policy that holds every request does not meet the coverage criterion.

These are controlled, AI-assisted examples with authored labels and a narrow evidence grammar. The score tests behavior on those conditions. Independent language judgments, unconstrained semantic support, and production error rates require different evidence.
