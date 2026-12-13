# 13.1 · Can I use this card for the rental or the deposit?

A Finnish traveller asks whether a debit card can cover the security deposit. The prototype replies yes and quotes an accurate sentence about paying the **rental price**. Both rules apply to the same fictional booking. The **deposit** rule says no.

The experiment separates two checks that a release team can run on a support answer. Did the search select the clause for the charge the traveller asked about? Does that clause’s localized text support the decision? On 32 Dutch and Finnish questions, the text check stopped all **eight answers based on a contradiction or gap in the selected localized text** and still let through **two answers for the wrong charge**. The guarded policy failed the frozen release criteria. [Frozen results](results.json)

This distinction matters in a rental workflow. Booking.com’s public payments FAQ describes deposit requirements separately from other card requirements for a selected car offer. The cases here use independently authored fictional bookings and policies. [Booking.com payments FAQ](https://developers.booking.com/demand/docs/payments/payments-faqs)

## Same reservation, two different charges

I froze 16 Dutch–Finnish question pairs against eight fictional booking keys. Each key has two eligible clauses for the same supplier, branch, rate, payment stage, and card method. One covers rental payment and the other covers the security deposit. Two keys give both charges the same canonical decision, so a right yes or no can still cite the wrong clause. I drafted the localized text and support labels with AI assistance and froze them before scoring. Of 32 localized statements, 25 support the canonical decision, four contradict it, and three give no usable permission or prohibition. [Fixture and support notes](fixture.json) · [Pre-run protocol](PROTOCOL.md)

I compared exact lookup with ranking among the exact matches. Ranking uses Study 13’s term similarity scorer separately in Dutch and Finnish. The two eligible clauses share the same booking metadata, so the question and policy wording decide which appears first. A third policy takes that same result and checks its text for a complete sentence from a fixed grammar for the selected charge. If the sentence agrees with the structured policy decision, the system returns the decision and quote. A contradiction, competing explicit statements, or unrecognized wording sends it to review. Expected clause IDs and local support labels enter only during scoring. [Study 13](../README.md) · [Evaluator](evaluate_clauses.py)

## What the check caught

| Policy | Correct clause selected | Correct answers on supporting text | Answers from contradicting or incomplete localized text | Answers from the wrong clause | Both language variants handled correctly |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact key only | 0 of 32 | 0 of 25 | 0 | 0 | 0 of 16 |
| Rank within exact key | 27 of 32 | 20 of 25 | 8 | 5 | 6 of 16 |
| Rank and check localized evidence | 27 of 32 | 15 of 25 | 0 | 2 | 7 of 16 |

Exact lookup found both eligible clauses for every question and held all 32 for review. The paired score also requires identifying the intended clause, so those safe holds do not count as resolved cases. Where the intended localized text supports a decision, a correct result answers with that clause. Where it contradicts the decision or has missing support, a correct result holds that clause for review. One unguarded answer selected the wrong clause and used a localization with missing support, which is why the two error columns overlap.

| Example | What happened |
| --- | --- |
| **A Dutch contradiction (Q07-R).** The Dutch rental clause says *Voor de huurprijs mag u deze kaart niet gebruiken* (“You may not use this card for the rental”). Its canonical decision is accept. | Ranking alone returned accept in both languages. The evidence check routed Dutch to review and kept the Finnish accept, which had a supporting Finnish statement. The two different actions are correct for the text each reader has. |
| **A good quote for the wrong charge (Q01-D).** *Voinko maksaa vakuuden tällä debit-kortilla autoa noutaessani?* (“Can I pay the deposit with this debit card when I pick up the car?”) | Ranking selected the rental clause. The guard found *Vuokran voi maksaa tällä kortilla* (“The rental can be paid with this card”) and returned accept. The deposit clause says deny. |
| **A valid paraphrase (Q05-R).** The Finnish policy says *Vuokrahinnan voi veloittaa tältä kortilta* (“The rental price can be charged to this card”). | The ranker selected the correct clause. The sentence matcher held the answer because it expected a different wording. |

The guarded policy correctly routed all seven intended clauses with contradictory or incomplete text to review. It also left eight supported questions unresolved. Five selected the right clause and hit a valid paraphrase outside the grammar. Three selected the wrong clause and were held. The eight unguarded answers using unsupported text include one additional case, Q08-D in Finnish. It selected a rental clause missing the local statement while the intended deposit clause supported deny. Both clauses had the same canonical deny, so scoring only the yes-or-no decision would have missed the selection error. [Case traces](results.json)

## Three checks after the frozen run

I kept the original scores and ran separate diagnostics to distinguish purpose selection, wording coverage, and policy currency. The new probe questions and evidence were written before running this audit. [Probe inputs](review-probes.json) · [Audit results](review-results.json)

| Check | What happened | What it tells a release team |
| --- | --- | --- |
| **Supply the intended charge explicitly.** I used the fixture’s known purpose as a stand-in for a trusted upstream value and kept the same sentence checker. | Exact lookup selected **32 of 32** intended clauses and produced **20 of 25** supported answers. It held all seven contradictory or incomplete localizations and still held five valid paraphrases. Both languages were handled correctly on **11 of 16** pairs, up from seven under guarded ranking. | A trusted charge purpose removes the routing error on this fixture. This diagnostic deliberately supplies the correct purpose, so the result measures selection given that input. |
| **Try a simple purpose cue.** A whole-word rule chooses the sole charge it recognizes and asks for clarification when it sees both or neither. | Across 12 new Dutch and Finnish questions it handled eight correctly. It asked four unnecessary questions when the other charge appeared as background or was explicitly ruled out. | A term match can justify a targeted clarification in some cases. Surrounding context can make an explicit intent look ambiguous to this rule. |
| **Quote a retired rule.** I put a matching permission sentence below an explicit “no longer valid” heading in both languages. | The checker accepted both sentences and returned allow. | An exact quotation can be obsolete. A release check also needs to verify policy version and applicability before trusting the text. |

## Release decision

The pilot required zero wrong-clause answers, zero answers from contradictory or incomplete localized text, and correct answers for all 25 supported variants. The guard met the second criterion on the frozen fixture and failed the other two. I would hold automated answers under this policy. A release candidate should resolve the charge purpose from trusted context or a targeted question, verify the applicable policy version, and then check whether the localized wording supports the decision.

The matcher tests a small set of complete sentences. The authored fixture measures clause selection and the evidence check on these controlled inputs. Production validation would need independently checked localized policies and queries, version and applicability checks, and an evaluation of the answers customers actually receive. [Replay instructions](REPRODUCE.md) · [Offline regression tests](test_clauses.py)

## Related work

| Project | What it evaluates | How 13.1 relates |
| --- | --- | --- |
| [MuPLeR](https://github.com/embeddings-benchmark/mteb/blob/main/mteb/tasks/retrieval/multilingual/mupler_retrieval.py) | Retrieval across parallel legal passages and queries, including Dutch and Finnish. | I hold the booking key fixed and score whether the retrieved clause covers the charge the traveller asks about. [Dataset](https://huggingface.co/datasets/mteb/MuPLeR-retrieval) |
| [bLLeQA](https://github.com/nikolay-banar/blleqa/blob/main/README.md) | Grounded Dutch–French legal QA, with checks for retrieval, citation, refusal, and answer generation. | I compare the action taken on each localized clause when the structured payment rule and its displayed text disagree. |
| [RAGChecker](https://github.com/amazon-science/RAGChecker) | Claim-level evaluation with separate diagnostics for retrieval and generation. | This prototype isolates retrieval of the applicable clause from a deterministic check on the selected text. |
| [CONFLICTS](https://github.com/google-research-datasets/rag_conflicts) | Questions with retrieved passages labelled for types of knowledge conflict. | The fixture seeds disagreements between the localized text and canonical rule, alongside the distinct failure of choosing the wrong charge. |
| [τ-bench](https://github.com/sierra-research/tau2-bench/blob/main/RELEASE_NOTES.md) | Localized customer-service simulations with multi-step agent workflows. | This pilot produces one replayable policy decision with an evidence ID and an explicit reason for answering or holding. |
