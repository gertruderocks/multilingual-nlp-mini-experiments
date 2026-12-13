# 13 · Same reservation, same answer

The same fictional renter asks in Dutch and Finnish whether they can pay with a debit card at pickup. A search ranker gives both questions the same answer and cites the same policy. It is the policy for a different branch.

I tested whether filtering by the supplied reservation details fixes that failure. A ranker using text and soft metadata scores chose the correct policy and decision in both languages for **2 of 8 complete reservations**. Applying an exact scope filter to the same ranking raised that to **8 of 8** in this pilot. Both policies asked for the required detail on all four incomplete reservations. [Saved results](results.json)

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

## Test design

I froze 16 fictional policy cards in Dutch and Finnish and 12 reservation situations with two language variants each. Four contrasts change one field at a time: pickup branch, supplier, booked rate, or payment stage. Each contrast has an incomplete version with two plausible policies that give opposite answers. The fixture fixes the expected evidence ID and decision or the field the system should ask for. I drafted the text with AI assistance. The fictional terms are test inputs. [Fixture](fixture.json) · [Pre-run protocol](PROTOCOL.md)

Both policies receive the same question and structured context. Both rank cards by language-specific term similarity plus a fixed bonus for each matching metadata field. The scope-filter policy requires the supplier, branch, rate, and payment stage to match exactly. It still ranks competing payment-method cards within that scope. A shared rule requests any missing field before ranking. The answer is the decision on the selected card. [Evaluator](run.py)

## What the paired score catches

| Measure | Soft context | Scope filter |
| --- | ---: | ---: |
| Complete reservations correct in both Dutch and Finnish | 2 of 8 | 8 of 8 |
| Complete reservations with the same decision in both languages | 4 of 8 | 8 of 8 |
| Language variants with wrong-scope evidence | 8 of 16 | 0 of 16 |
| Missing-context questions with the correct clarification | 8 of 8 | 8 of 8 |
| Contrasts with both complete outcomes correct in both languages | 0 of 4 | 4 of 4 |

With soft context, the Dutch and Finnish versions each scored 4 of 8 on complete reservations. They were right on the same reservation only twice. The pair score exposed that gap, and the evidence IDs distinguished a genuinely supported decision from agreement on the wrong card. The shared clarification rule accounts for both policies’ identical scores on missing context. The scoped policy met the frozen pilot criteria. [Saved results](results.json) · [Regression checks](test_policy.py)

The result is scoped to the authored cards and trusted metadata in this pilot. All eight complete reservations have an applicable card. The ranker operates on the card language that matches the query, so the paired result checks consistency across localized indexes. Free-text context extraction, naturalness of the phrasing, production coverage, and generated answers would need their own evaluations. The prototype can be replayed locally using Python’s standard library. [Replay and case walkthrough](REPRODUCE.md)

## Related Dutch NLP work

| Project | What it evaluates | How this pilot relates |
| --- | --- | --- |
| [DUMB](https://github.com/wietsedv/dumb) | Dutch language-model performance across a collection of understanding tasks. | The fixture measures a specific decision and its supporting evidence when a reservation fact changes. |
| [MTEB-NL](https://leaderboard.mteb.org/benchmark/MTEB-nld-v1) | Dutch embedding performance across retrieval, reranking, and other task families. [MTEB repository](https://github.com/embeddings-benchmark/mteb) | The pilot holds the ranker fixed and checks which policies are eligible before choosing the top result. |
| [bLLeQA](https://github.com/nikolay-banar/blleqa/blob/main/README.md) | Aligned Dutch and French legal questions, answers, and supporting articles for retrieval and grounded QA evaluation. | The rental fixture uses paired Dutch and Finnish questions with nearly identical policies whose applicability changes with the reservation. |
| [τ-bench](https://github.com/sierra-research/tau2-bench/blob/main/RELEASE_NOTES.md) | Localized customer-service simulations for multi-step agent workflows. | The pilot isolates one grounded decision and exposes the document and context behind each outcome. |
