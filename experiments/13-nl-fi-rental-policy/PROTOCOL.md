# Study 13 protocol · Dutch and Finnish rental policies

## Decision

Can a support system retrieve the policy that applies to a fictional rental and give the correct payment decision in both Dutch and Finnish? Compare soft use of booking context with exact filtering by four booking fields. Hold the text ranker, query, context, and decision logic fixed.

## Freeze cases and evidence

Use 16 original fictional rental policies, each with a Dutch and a Finnish version under one evidence ID. Freeze 12 reservation situations with a Dutch and a Finnish question for each. Four groups each contain two complete cases and a case missing one field. In each complete pair, change one of the pickup branch, supplier, booked rate, or payment stage. The expected decision flips. The incomplete case leaves two plausible rules with opposing answers.

The case file provides the known reservation and requested payment method separately from the question. The text is authored with AI assistance. Suppliers, rates, and policy terms are fictional. The expected card ID, decision, and clarification fields are recorded per situation before scoring. The retrieval policies receive the question and supplied context. Expected outputs are used in scoring. [Frozen fixture](fixture.json)

## Policies

Build a separate text index for each language over all 16 cards. Tokenize into Unicode words after NFC normalization and case folding. Use raw term counts weighted by smoothed inverse document frequency and rank by cosine similarity. Score every card as text similarity plus 0.10 for each exact match between its metadata and the supplied supplier, branch, rate, stage, and payment method. Use the card ID to break ties.

Both policies receive the same input and score with the same index.

| Policy | Eligible cards |
| --- | --- |
| Soft context | Keep all cards in the ranking. |
| Scope filter | Require equal supplier, branch, rate, and payment stage. Keep cards for other payment methods in scope so the search still has to rank the intended rule. |

Each complete scope has two cards for different payment methods. Both policies ask for the missing context before searching if any required field is absent. If scope filtering finds no eligible cards, ask for clarification. With a selected card, use its structured accept or deny decision.

## Scoring and gate

- A language variant is correct when its decision and evidence ID match the fixture. A clarification must request the expected fields and cite no card.
- A reservation passes the primary metric when **both** its Dutch and Finnish variants are correct. Record same-decision and same-evidence agreement separately so two matching errors cannot pass.
- Count wrong-scope selections and wrong payment methods separately, including when they give the expected yes-or-no answer. For each of the four contrast groups, check whether both complete cases get the expected decision and evidence in both languages. Track errors on the eight missing-context questions.
- A scoped prototype meets the pilot gate if all complete and missing-context pairs pass, all four tested decision flips work in both languages, and the scoped policy improves exact paired cases over soft context. A pass on these constructed cases supports further development on fresh cases.

This pilot assumes the supplied context is accurate. It measures retrieval and a structured policy decision given that context. Naturalness and equivalence of the Dutch and Finnish text, extraction of booking facts, answer generation, and actual rental workflows require separate evaluation.
