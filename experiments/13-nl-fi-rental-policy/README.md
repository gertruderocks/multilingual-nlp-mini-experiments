# 13 · Same reservation, same answer

The same fictional renter asks in Dutch and Finnish whether they can pay with a debit card at pickup. A search ranker returns “yes” in both languages and selects the same policy ID. The booked branch requires “no.” This is a release risk because a traveller could arrive with a card that branch does not accept.

I tested whether requiring policies to match the supplied reservation details fixes that failure. At the frozen setting, a ranker using text and metadata scores chose the correct policy and decision in both languages for **2 of 8 complete reservations**. Applying an exact filter to the same ranking raised that to **8 of 8**. The contribution is a replayable release check that counts a reservation as correct only when **both** languages select the applicable policy and return the right decision, or both ask for the required missing detail. [Frozen results](results.json)

## A language switch and a branch switch

> **Nederlands:** Kan ik bij het ophalen aan de balie met een betaalpas betalen?
>
> **Suomi:** Voinko maksaa debit-kortilla noutopisteen tiskillä?
>
> **English:** Can I pay with a debit card at the pickup counter?

The first two rows use identical wording within each language. Only the pickup branch changes. The last row tests an equivalent question with the branch missing from the reservation context.

| Booked pickup branch | Expected in both languages | Soft context | Scope filter |
| --- | --- | --- | --- |
| `FI-B01` | Accept, `C03` | Accept, `C03` | Accept, `C03` |
| `FI-B02` | Deny, `C04` | Accept, `C03` | Deny, `C04` |
| Missing | Ask for the branch | Ask for the branch | Ask for the branch |

The middle row is the failure a language-agreement metric would miss. The system returned the same decision from the same wrong policy in Dutch and Finnish. Both ranking policies get the same booked branch identifier. One gives a card a score bonus for a match. The other also removes cards for any conflicting branch. [Cases S03, S04 and S10](fixture.json) · [Ranked evidence and decisions](results.json)

Rental payment guidance depends on the offer. Booking.com’s public integration documentation describes fetching terms for a selected car offer in a requested language, and its payments FAQ distinguishes rental payment from the card required as a guarantee at pickup. This study uses independently authored fictional policies to test that kind of applicability decision. [Car rental terms API](https://developers.booking.com/demand/docs/open-api/3.3/demand-api/cars/terms-and-conditions) · [Payments FAQ](https://developers.booking.com/demand/docs/payments/payments-faqs)

## Test design

I froze 16 fictional policy cards in Dutch and Finnish and 12 reservation situations with two questions each. Branch, supplier, and rate contrasts change one supplied booking field and keep the question identical within each language. The payment-stage contrast changes the supplied stage and updates the wording to distinguish online payment from pickup. Each group includes a case with a missing field and two plausible policies that give opposite answers. The fixture fixes the expected policy ID and decision or the field the system should ask for. I drafted the Finnish and Dutch text with AI assistance. [Fixture](fixture.json) · [Pre-run protocol](PROTOCOL.md)

Both policies receive the same question and structured context. Both rank cards by language-specific TF-IDF cosine similarity, with a 0.10 bonus per matching metadata field. The scope filter then requires the supplier, branch, rate, and payment stage to match exactly. The payment method still influences ranking through the text and metadata score. A shared rule requests any missing field before ranking. The output is the selected card’s structured accept or deny decision, or a request for clarification with the needed field. [Evaluator](run.py)

## What the paired score catches

| Measure | Soft context | Scope filter |
| --- | ---: | ---: |
| Complete reservations correct in both Dutch and Finnish | 2 of 8 | 8 of 8 |
| Complete reservations with the same decision in both languages | 4 of 8 | 8 of 8 |
| Language variants with wrong-scope evidence | 8 of 16 | 0 of 16 |
| Missing-context questions with the correct clarification | 8 of 8 | 8 of 8 |
| Contrast groups with both complete reservations correct in both languages | 0 of 4 | 4 of 4 |

With soft context, the Dutch and Finnish versions each scored 4 of 8 on complete reservations. They were right on the same reservation only twice. The pair score exposed that gap, and the evidence IDs distinguished a genuinely supported decision from agreement on the wrong card. The shared clarification rule accounts for both policies’ identical scores on missing context. The scoped policy met the frozen pilot criteria. [Saved results](results.json) · [Regression checks](test_policy.py)

## Checks after the frozen run

I kept the original results and ran four diagnostics. These checks reuse the small fixture and include two deliberate input changes. [Audit code](audit.py) · [Saved audit results](audit-results.json)

| Check | What happened | What the result supports |
| --- | --- | --- |
| **Increase the metadata bonus.** | Soft ranking rose from 2 of 8 complete pairs at the frozen 0.10 setting to 5 of 8 at 0.25 and 8 of 8 at both 0.50 and 1.00. The filter stayed at 8 of 8 across those settings. | A stronger soft scorer tied the filter here. Filtering makes an incompatible policy ineligible regardless of its text score. |
| **Look up all five fields exactly.** | A language-independent lookup got all eight complete pairs right and requested the missing field for all four incomplete pairs. | When the system has trusted values for all five fields and each tuple identifies one policy, an exact lookup is the simpler choice on this fixture. |
| **Swap one supplied booking field.** | I replaced one field with its value from the opposite case in each contrast, keeping the original question and expected result. All 16 language variants selected cards that fit the supplied context and returned the wrong decision for the actual fictional booking. | The filter enforces the context it receives. A valid-looking but incorrect value can survive the filter and reverse a decision. |
| **Leave the card type implicit in the question.** | With the same supplied debit-card context, *Kan ik hiermee betalen bij het ophalen?* selected the debit policy and returned deny. *Voinko maksaa tällä autoa noutaessani?* selected a credit-card policy for the correct branch and returned accept. Exact lookup still returned deny in both languages. | Passing the branch, supplier, rate, and stage filter leaves room for a wrong payment method. On this authored wording pair, giving a soft score to the known card type did not reliably protect it. |

## Release recommendation

For this prototype, I would verify the supplied reservation fields and use a five-field lookup when those fields identify a unique policy. I would keep the Dutch–Finnish paired check as a regression test regardless of which retrieval method is used. For ambiguous cases, the same check can require a request for the conflicting or missing detail. In the runner, a missing field and a complete reservation with no applicable card both return `clarify`, with different reasons. A support interface could ask a specific question for the former and explain the coverage gap for the latter.

The next test should use fresh reservations with conflicting or missing context and multiple clauses for the same five-field key. It should check whether the localized text supports the chosen decision as well as whether the selected ID is correct. That would test where retrieval contributes and where the canonical decision and localized policy can drift apart.

## Related work

| Project | What it evaluates | How this pilot relates |
| --- | --- | --- |
| [DUMB](https://github.com/wietsedv/dumb) | Dutch language-model performance across a collection of understanding tasks. | The fixture measures a specific decision and its supporting evidence when a reservation fact changes. |
| [MTEB-NL](https://leaderboard.mteb.org/benchmark/MTEB-nld-v1) | Dutch embedding performance across retrieval, reranking, and other task families. [MTEB repository](https://github.com/embeddings-benchmark/mteb) | The pilot holds the ranker fixed and checks which policies are eligible before choosing the top result. |
| [MuPLeR](https://huggingface.co/datasets/mteb/MuPLeR-retrieval) | Retrieval over parallel legal passages and queries, including Dutch and Finnish. [MTEB task code](https://github.com/embeddings-benchmark/mteb/blob/main/mteb/tasks/retrieval/multilingual/mupler_retrieval.py) | The pilot keeps a booking identity fixed across languages and checks whether retrieved evidence gives the applicable payment decision. |
| [bLLeQA](https://github.com/nikolay-banar/blleqa/blob/main/README.md) | Aligned Dutch and French legal questions, answers, and supporting articles for retrieval and grounded QA evaluation. | The rental fixture uses counterfactual booking details to make nearly identical policies lead to opposite outcomes, with exact IDs and decisions for scoring. |
| [τ-bench](https://github.com/sierra-research/tau2-bench/blob/main/RELEASE_NOTES.md) | Localized customer-service simulations for multi-step agent workflows. | The pilot isolates one grounded decision and exposes the document and context behind each outcome. |

The paired score checks the localized versions of a structured policy lookup. Both languages search their own text indexes, and both use the same canonical decision attached to the selected policy. Assessing whether localized text actually supports that decision would require a separate test for conflicts or stale translations. The prototype runs locally using Python’s standard library. [Replay and case walkthrough](REPRODUCE.md)
