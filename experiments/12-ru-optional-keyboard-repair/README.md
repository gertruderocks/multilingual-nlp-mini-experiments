# 12 · Optional keyboard correction for Russian help search

Russian Calc help search can catch a word typed on the wrong keyboard layout even when it already returned pages. In this study, checking for a missing word put the known guide in the first three for **12 of 12** mistyped queries if the reader accepted the suggestion. Waiting for an empty list did so for **10 of 12**. The original query and results stayed available in every tested interaction. A guard for explicit code lookups blocked two misleading offers, and three literal lookups still received one. The suggestion policies failed the criteria for a broader trial.

## Test design

Study 11 compared triggers for silently rewriting a query, and one trigger changed an intentional identifier. Here I built a command-line prototype that returns the typed query, its ranked results, and an optional correction. Dismissing leaves the query and ranking intact. Accepting runs the offered query. Readers can also set literal mode, which turns off suggestions for their request. [Study 11](../11-ru-calc-keyboard-repair/README.md) · [Prototype](optional_repair.py)

I reused the same 40 Russian LibreOffice Calc Help 26.2 pages and the same surface-form BM25 ranker. I froze 24 new queries, drafted with AI assistance, before the run. Twelve help queries had one Cyrillic word deliberately typed on a US layout. Each had a target guide with documented instructions for the task. The unchanged controls included six literal lookups, four ordinary help queries, and two requests outside the collection’s intended coverage. The target IDs and evidence notes were fixed using the source guides. [Frozen queries and evidence](queries.json) · [Source manifest](../11-ru-calc-keyboard-repair/corpus-manifest.json) · [Protocol](PROTOCOL.md)

All three policies check the same candidate rule. An unprotected ASCII-letter token must be missing from the index as typed and present after mapping to Cyrillic. Exactly one distinct token must qualify. The policies differ in when they offer that correction. One checks only after an empty result list. Another checks even when other words return pages. The third adds a guard that skips suggestions for queries starting with *код* (“code”) or *артикул* (“item number”). The prototype decides from the typed query, the index, and the literal-mode setting. The fixture labels are used to score the outputs.

## What happened when a correction was offered

I separately counted exact offers, known-guide rank, and unexpected offers on unchanged queries. The rank column uses the ranking after accepting the suggestion. When there is no suggestion, it uses the original ranking. Literal search already had the known guide in the first three on 9 of the 12 mistyped inputs. With the intended spelling, the same ranker did so on all 12.

| Policy | Exact correction offered, out of 12 mistyped queries | Known guide in the first three if accepted, out of 12 | False offers, out of six literal lookups |
| --- | ---: | ---: | ---: |
| Check after empty results | 1 | 10 | 2 |
| Check for a missing token | 11 | 12 | 5 |
| Check for a missing token with the code-prefix guard | 11 | 12 | 3 |

Neither missing-token policy lost a top-three guide relative to the empty-results policy. Both added the same two guides. None of the policies offered a change to the four ordinary help queries or two out-of-scope controls. In literal mode, all three always returned the typed query and suppressed the offer. [Per-query results](results.json)

| Typed query | Intended task | What the prototype did |
| --- | --- | --- |
| `формат ячейки по ajhvekt` | *формат ячейки по формуле* (“format a cell using a formula”) | Accepting moved the known guide into second place. The number of matched pages stayed at 32. [Source guide](https://help.libreoffice.org/26.2/ru/text/scalc/guide/cellstyle_by_formula.html) |
| `добавить hfphzlyjcnm` | *добавить разрядность* (“increase displayed decimal places”) | Accepting moved the known guide into first place. The number of matched pages stayed at five. [Source guide](https://help.libreoffice.org/26.2/ru/text/scalc/guide/format_value.html) |
| `код ajhvekt` | Look up the literal code `ajhvekt` | The unguarded policy offered *код формуле*. The code-prefix guard suppressed that offer. |
| `настройка pflfnm Calc` | Look up a setting named `pflfnm` | The guard still offered *задать* (“set” or “define”) in place of the literal name. The reader could ignore that offer or use literal mode. |

One mistyped query received no correction under any policy. In *печатать сетку листа* (“print the worksheet gridlines”), the mapped word *сетку* had no exact match in the index. The remaining words put the known guide third. This shows how eligibility and guide rank can differ even within the same index. [Source guide](https://help.libreoffice.org/26.2/ru/text/scalc/guide/print_details.html) · [Saved case D09 in the results](results.json)

## Release decision

The pre-set criteria for a broader trial were a net improvement over the empty-results policy, zero false offers on unchanged inputs, and no changes to the original view before acceptance or on dismissal. Both missing-token policies met the recovery and state checks. Both failed the false-offer criterion. The code-prefix guard removed two false offers without losing a known-guide result on this fixture. The remaining failures show where an explicit literal-search option protects the reader better than a two-word heuristic.

The fixture measures recovery of a known source guide and preservation of search state. Broader relevance, error prevalence, and suggestion uptake would require judgments on returned pages and observations from representative searches. The release check runs independently on synthetic test pages, including a case that changes the top result only after acceptance. [Regression tests](test_optional_repair.py) · [GitHub Actions workflow](../../.github/workflows/russian-search-regression.yml) · [Replay and CLI examples](REPRODUCE.md)
