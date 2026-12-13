<a name="13--same-reservation-same-answer"></a>

# 13 · Finding the right car rental policy in Dutch and Finnish

A traveller asks whether they can use a debit card when they pick up a rental car. In this simulated support test, the system says yes in both Dutch and Finnish. It found a rule for a different pickup location. The branch the traveller actually booked rejects debit cards for that reservation.

I tested two ways to choose the rule. Giving policies a higher score when they matched the booking got **2 of 8 complete reservations** right in both languages. Filtering out policies that conflicted with key booking details raised that to **8 of 8** on the same cases. A later check also got all eight right by looking up the rule using all five booking fields, when each combination identified one policy.

I built a release check that verifies the policy and decision in both languages. Agreement across languages can hide a shared mistake. [Saved results](results.json) · [Replay the study](REPRODUCE.md)

<a name="a-language-switch-and-a-branch-switch"></a>

## One booking field changes the answer

Two fictional reservations differ only in their pickup location. Both travellers ask the same question within each language. A third reservation omits the pickup location.

| Pickup location | Correct response | Ranking with a score bonus | Ranking with a filter |
| --- | --- | --- | --- |
| Branch that accepts debit (`FI-B01`) | Yes, rule `C03` | Yes, rule `C03` | Yes, rule `C03` |
| Branch that rejects debit (`FI-B02`) | No, rule `C04` | Yes, rule `C03` | No, rule `C04` |
| Missing | Ask for the branch | Ask for the branch | Ask for the branch |

The results in each row are the same in Dutch and Finnish. For `FI-B02`, a bonus for matching the branch leaves the wrong rule eligible. The filter removes it. [Cases S03, S04 and S10](fixture.json) · [Ranked evidence and decisions](results.json)

<details>
<summary>Question wording in Dutch, Finnish, and English</summary>

> **Nederlands:** Kan ik bij het ophalen aan de balie met een betaalpas betalen?
>
> **Suomi:** Voinko maksaa debit-kortilla noutopisteen tiskillä?
>
> **English:** Can I pay with a debit card at the pickup counter?

</details>

## Test design

I froze 16 fictional policy records and 12 reservations, each with a Dutch and a Finnish question. Eight reservations supply all the required fields. Four leave out one field. For branch, supplier, and rate, I changed the booking field and kept the question wording fixed within each language. For payment stage, I changed the field and the wording to distinguish paying online from paying at pickup. Each group has two plausible rules that give opposite answers. I drafted the Dutch and Finnish text with AI assistance. [Test cases](fixture.json) · [Pre-run protocol](PROTOCOL.md)

Both methods receive the same question and booking fields. They rank the policy text in the language of the question using TF-IDF cosine similarity, a word-overlap score that gives more weight to terms that occur in fewer policies. Each matching booking field adds 0.10 to the score. The filtered method uses the same scores and restricts eligibility to policies that match the supplier, pickup branch, rate, and payment stage. The payment method still contributes to the score. Both methods ask for a required field if it is missing. [Evaluator](run.py)

The prototype selects a policy and returns the accept or deny decision stored with it. A reservation passes when both languages select the expected policy and decision, or both ask for the required missing detail.

<a name="what-the-paired-score-catches"></a>

## Results

| Measure | Ranking with a score bonus | Ranking with a filter |
| --- | ---: | ---: |
| Complete reservations correct in both Dutch and Finnish | 2 of 8 | 8 of 8 |
| Complete reservations with the same decision in both languages | 4 of 8 | 8 of 8 |
| Questions answered using a policy that conflicted with the filter fields | 8 of 16 | 0 of 16 |
| Missing-context questions with the correct clarification | 8 of 8 | 8 of 8 |
| Contrast groups with both complete reservations correct in both languages | 0 of 4 | 4 of 4 |

With the score bonus, each language got four of eight complete reservations right on its own. Only two reservations were right in both. Scoring each reservation as a pair exposed that gap. Both methods handled missing fields equally because they share the same rule for asking about them. The filtered method met the pre-run criteria on this fixture. [Saved results](results.json) · [Regression checks](test_policy.py)

## Release recommendation

For this prototype, I would verify the supplied reservation fields and use exact lookup when the supplier, branch, rate, payment stage, and payment method together identify one policy. I would keep the paired test as a regression check regardless of the selection method. The runner distinguishes a missing field from a complete booking without an applicable policy. A support interface could ask for the specific field in the first case and explain the coverage gap in the second.

## Checks after the frozen run

I kept the original results and ran four diagnostics. These checks reuse the small fixture and include two deliberate input changes. [Audit code](audit.py) · [Saved audit results](audit-results.json)

| Check | What happened | What the result supports |
| --- | --- | --- |
| **Increase the metadata bonus.** | Soft ranking rose from 2 of 8 complete pairs at the frozen 0.10 setting to 5 of 8 at 0.25 and 8 of 8 at both 0.50 and 1.00. The filter stayed at 8 of 8 across those settings. | A stronger soft scorer tied the filter here. Filtering makes an incompatible policy ineligible regardless of its text score. |
| **Look up all five fields exactly.** | A language-independent lookup got all eight complete pairs right and requested the missing field for all four incomplete pairs. | When the system has trusted values for all five fields and each tuple identifies one policy, an exact lookup is the simpler choice on this fixture. |
| **Swap one supplied booking field.** | I replaced one field with its value from the opposite case in each contrast, keeping the original question and expected result. All 16 language variants selected cards that fit the supplied context and returned the wrong decision for the actual fictional booking. | The filter enforces the booking details it receives. A valid-looking but incorrect value can survive the filter and reverse a decision. |
| **Leave the card type implicit in the question.** | With the same supplied debit-card context, *Kan ik hiermee betalen bij het ophalen?* selected the debit policy and returned deny. *Voinko maksaa tällä autoa noutaessani?* selected a credit-card policy for the correct branch and returned accept. Exact lookup still returned deny in both languages. | Passing the branch, supplier, rate, and stage filter leaves room for a wrong payment method. On this authored wording pair, giving a soft score to the known card type did not reliably protect it. |

## Rental policy context

Booking.com’s public integration documentation describes fetching terms for a selected car offer in a requested language. Its payments FAQ distinguishes rental payment from the card required as a guarantee at pickup. I used independently authored fictional policies to test the same kind of rule selection. [Car rental terms API](https://developers.booking.com/demand/docs/open-api/3.3/demand-api/cars/terms-and-conditions) · [Payments FAQ](https://developers.booking.com/demand/docs/payments/payments-faqs)

## Related work

| Project | What it evaluates | How this pilot relates |
| --- | --- | --- |
| [DUMB](https://github.com/wietsedv/dumb) | Dutch language-model performance across a collection of understanding tasks. | The fixture measures a specific decision and its supporting evidence when a reservation fact changes. |
| [MTEB-NL](https://leaderboard.mteb.org/benchmark/MTEB-nld-v1) | Dutch embedding performance across retrieval, reranking, and other task families. [MTEB repository](https://github.com/embeddings-benchmark/mteb) | The pilot holds the ranker fixed and checks which policies are eligible before choosing the top result. |
| [MuPLeR](https://huggingface.co/datasets/mteb/MuPLeR-retrieval) | Retrieval over parallel legal passages and queries, including Dutch and Finnish. [MTEB task code](https://github.com/embeddings-benchmark/mteb/blob/main/mteb/tasks/retrieval/multilingual/mupler_retrieval.py) | The pilot keeps a booking identity fixed across languages and checks whether retrieved evidence gives the applicable payment decision. |
| [bLLeQA](https://github.com/nikolay-banar/blleqa/blob/main/README.md) | Aligned Dutch and French legal questions, answers, and supporting articles for retrieval and grounded QA evaluation. | The rental fixture uses counterfactual booking details to make nearly identical policies lead to opposite outcomes, with exact IDs and decisions for scoring. |
| [τ-bench](https://github.com/sierra-research/tau2-bench/blob/main/RELEASE_NOTES.md) | Localized customer-service simulations for multi-step agent workflows. | The pilot isolates one grounded decision and exposes the document and context behind each outcome. |

The prototype runs locally using Python’s standard library. [Replay and case walkthrough](REPRODUCE.md)

## Next and related studies

One rental booking can have separate rules for paying the rental price and covering the deposit. Study 13.1 checks whether the system picks the rule for the right charge and whether its wording supports the answer in each language. [13.1 · Rental payment or deposit](clause-check/README.md)

Study 14 moves to hotel search and tests how a short list of candidates can hide rooms that meet a traveller’s requirements. [14 · Dutch hotel search with required and excluded amenities](../14-nl-amenity-search/README.md)

[All experiments](../../README.md)
