# 13.1 · Can I use this card for the rental or the deposit?

The same verified rental reservation can have two rules for the same card. A traveller might be allowed to pay the rental price with it and still need another card for the security deposit. Study 13 showed why support search needs the right reservation. This follow-up tests whether it can then choose the right charge and verify that the Dutch or Finnish policy text supports the decision. [Study 13](../README.md)

Ranking within the verified reservation selected the correct clause on **27 of 32 questions**. Checking the localized text reduced answers based on contradictory or incomplete statements from **eight to zero**. It still allowed **two wrong-clause answers** and sent **five correctly selected, supporting paraphrases** to review. The guarded policy failed the criteria for automated answers on this fixture. [Frozen results](results.json)

## Same reservation, two different charges

Each of eight new fictional booking keys has two eligible clauses under the same supplier, branch, rate, payment stage, and card method. One covers the rental payment and the other covers the security deposit. The dataset has 16 Dutch–Finnish question pairs. Some clauses share the same canonical decision, so a plausible yes or no can still come from the wrong clause. I drafted the text and support labels with AI assistance and froze them before scoring. Of 32 localized clause statements, 25 support the canonical decision, four contradict it, and three give no usable permission or prohibition. [Fixture and support notes](fixture.json) · [Pre-run protocol](PROTOCOL.md)

I compared exact lookup with ranking among the exact matches. The ranking uses the same text scorer as Study 13 separately in Dutch and Finnish. Both eligible clauses share the booking metadata, so the ranking depends on the question and policy wording. A third policy uses that same ranking and checks the selected localized text for a complete sentence about its charge. If the sentence agrees with the canonical decision, the policy returns the decision and the sentence. A contradiction, competing explicit statements, or unrecognized wording sends it to review. The evaluator uses the frozen expected clause and local support labels only for scoring. [Evaluator](evaluate_clauses.py)

## What the check caught

| Policy | Correct clause selected | Correct answers on supporting text | Answers from contradicting or incomplete localized text | Answers from the wrong clause | Both language variants handled correctly |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact key only | 0 of 32 | 0 of 25 | 0 | 0 | 0 of 16 |
| Rank within exact key | 27 of 32 | 20 of 25 | 8 | 5 | 6 of 16 |
| Rank and check localized evidence | 27 of 32 | 15 of 25 | 0 | 2 | 7 of 16 |

Exact lookup returned both eligible clauses for every question and sent the unresolved purpose to review. Paired correctness requires selecting the expected clause and then answering from supporting text or correctly routing that clause to review. An unsupported answer may also come from the wrong clause, so the two error columns can overlap.

| Example | What happened |
| --- | --- |
| **A Dutch contradiction (Q07-R).** The Dutch rental clause says *Voor de huurprijs mag u deze kaart niet gebruiken* (“You may not use this card for the rental”). Its canonical decision is accept. | Ranking alone returned accept in both languages. The evidence check routed Dutch to review and kept the Finnish accept, which had a supporting Finnish statement. The two different actions are correct for the text each reader has. |
| **A good quote for the wrong charge (Q01-D).** The Finnish question asks whether a debit card can cover the deposit. | Ranking selected the rental clause. The guard found *Vuokran voi maksaa tällä kortilla* (“The rental can be paid with this card”) and returned accept. The deposit clause says deny. The quote supports its own charge, which is different from the one the reader asked about. |
| **A valid paraphrase (Q05-R).** The Finnish policy says *Vuokrahinnan voi veloittaa tältä kortilta* (“The rental price can be charged to this card”). | The ranker selected the correct clause. The sentence matcher held the answer because it expected a different wording. |

The guarded policy correctly routed all seven intended clauses with contradicting or incomplete localized text to review. It also left eight questions about supporting text unresolved. Five had the right clause and a valid paraphrase outside the grammar. Three had selected the wrong clause and were held back. The remaining two wrong-clause answers show why a text check can pass even when the retrieval result is inapplicable. [Case traces](results.json)

## Release decision

The pilot required zero wrong-clause answers, zero answers from contradictory or incomplete localized text, and correct answers for all 25 supported variants. The guard met the second criterion and failed the other two. For a support prototype, I would resolve the charge purpose explicitly when two clauses share a reservation, then verify the localized text for that clause. If the purpose is unclear, a useful clarification asks whether the traveller means the rental payment or the deposit.

The matcher tests a small set of complete sentences. The authored labels support this fixture’s contrast between the two charges and intentionally incomplete or contradictory text. Testing new phrasing or a general-purpose language model would require a separate evaluation. [Replay instructions](REPRODUCE.md) · [Offline regression tests](test_clauses.py)
