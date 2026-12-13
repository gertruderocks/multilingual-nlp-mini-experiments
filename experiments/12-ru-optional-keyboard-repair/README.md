# 12 · Optional keyboard correction for Russian help search

A keyboard correction can retrieve a better guide and still be the wrong thing to offer. I tested that distinction in Russian Calc help search. Compared with suggesting a correction only after an empty result list, checking for a missing word brought **two more known guides into the first three** when I simulated accepting each offer. The opt-in prototype preserved the typed query and rankings before acceptance and on dismissal. A guard for explicit code lookups cut false offers from **five to three of six literal lookups**. The remaining offers failed the criteria for a broader trial.

## Test design

Support search may see the same sequence of letters in a mistyped help request and a deliberate identifier lookup. In Study 11, silently repairing a query changed one such identifier. I built a command-line prototype with three explicit outcomes. An offer leaves the literal results visible. Dismissal clears only the suggestion. Acceptance runs the offered query. The caller can also set literal mode, which turns off suggestions for that request while leaving the ranking as typed. [Study 11](../11-ru-calc-keyboard-repair/README.md) · [Prototype](optional_repair.py)

I reused 40 Russian LibreOffice Calc Help 26.2 pages and BM25, a ranker that uses word matches. I froze 24 new queries, drafted with AI assistance, and their expected guide IDs before scoring. Twelve help queries had one Cyrillic word deliberately typed on a US layout. Each was based on instructions in one source guide. The unchanged controls included six literal lookups, four ordinary help queries, and two requests outside the collection’s intended coverage. Five literal controls deliberately reused a key sequence from a mistyped help query to expose plausible false offers. [Frozen queries and evidence](queries.json) · [Source manifest](../11-ru-calc-keyboard-repair/corpus-manifest.json) · [Protocol](PROTOCOL.md)

All three policies check the same candidate rule. An unprotected ASCII-letter token must be missing from the index as typed and present after mapping to Cyrillic. Exactly one distinct token must qualify. The policies differ in when they offer that correction. One checks only after an empty result list. Another checks even when other words return pages. The third adds a guard that skips suggestions for queries starting with *код* (“code”) or *артикул* (“item number”). The prototype decides from the typed query, the index, and the literal-mode setting. The fixture labels are used to score the outputs.

## Offers, rankings, and search state

I simulated accepting each available offer and carried forward the original ranking when no offer was made. Before any acceptance, the known guide was in the first three on 9 of the 12 mistyped inputs. With the intended spelling, the same ranker found all 12. The policy comparison below uses literal mode off on all 24 queries. I tested literal mode on separately for every query under each policy.

| Policy | Exact corrections offered, out of 12 mistyped queries | Known guide in the first three after simulated acceptance, out of 12 | False offers, out of six literal lookups |
| --- | ---: | ---: | ---: |
| Check after empty results | 1 | 10 | 2 |
| Check for a missing token | 11 | 12 | 5 |
| Check for a missing token with the code-prefix guard | 11 | 12 | 3 |

Both missing-token policies made 11 exact offers and brought the same two guides into the first three, with zero top-three losses relative to the empty-results policy. The twelfth case already had its target in third place. Its intended word *сетку* (“grid,” in the accusative) had no exact match in the index, so the rule abstained. All false offers came from the literal controls. Across **72 query–policy combinations**, every initial and dismissed view retained the original query and ranking, and explicit literal mode suppressed every offer. [Per-query results](results.json)

### The same keystrokes can mean two things

| Typed query | Reader’s intent | What happened |
| --- | --- | --- |
| `формат ячейки по ajhvekt` | *формат ячейки по формуле* (“format a cell using a formula”) | Accepting under either missing-token policy moved the known guide into second place. The match count stayed at 32. [Source guide](https://help.libreoffice.org/26.2/ru/text/scalc/guide/cellstyle_by_formula.html) |
| `код ajhvekt` | Look up the literal code `ajhvekt` | The broad missing-token policy tried to replace the code with *формуле*. The guard recognized *код* at the start and held back the offer. |
| `артикул cbvdjk` | Look up the literal item number `cbvdjk` | Literal search returned zero pages. Even the empty-results-only policy offered to change the identifier to *символ* (“symbol”). The guard suppressed it. |
| `cdzpfnm` | Look up the exact identifier `cdzpfnm` | All three default policies offered *связать* (“link”). With explicit literal mode on, the prototype preserved the exact input and its empty result list. |

The frozen task queries never began with either lookup prefix, so I ran one additional diagnostic. In `код ajhvfnf для ведущих нулей`, the reader wants a format code for leading zeros. The broad policy correctly offered *код формата для ведущих нулей*. The guard suppressed it, and the known guide stayed third under both policies. This check exposes a valid correction the guard can miss. It sits outside the frozen totals. [Leading-zero guide](https://help.libreoffice.org/26.2/ru/text/scalc/guide/integer_leading_zero.html) · [Diagnostic replay](REPRODUCE.md#replay-the-post-run-diagnostic)

## Release decision

The pre-set criteria were a net improvement over the empty-results policy, zero false offers on unchanged inputs, and zero interaction-state failures. Both missing-token policies met the recovery and state checks, and both failed the false-offer criterion. I would keep the opt-in interface and explicit literal mode in the prototype. A next evaluation of default offers should include both literal lookups without explicit cues and genuine help queries beginning with *код* or *артикул*.

The fixture measures recovery of a known source guide and preservation of search state. Broader relevance, error prevalence, and suggestion uptake would require judgments on returned pages and observations from representative searches. The release check runs independently on synthetic test pages, including a case that changes the top result only after acceptance. [Regression tests](test_optional_repair.py) · [GitHub Actions workflow](../../.github/workflows/russian-search-regression.yml) · [Replay and CLI examples](REPRODUCE.md)

## Related work

The projects below informed the design comparison. All scores in this study come from the same Calc index.

| Project | Published approach | What this study tests |
| --- | --- | --- |
| [ruby-lang-correct](https://github.com/fuCtor/ruby-lang-correct#hints) | Its autocomplete example tries a layout correction only when the typed query returns nothing. | I use the empty-list trigger as a baseline and check false offers even when the result list is empty. |
| [Wikimedia CirrusSearch](https://github.com/wikimedia/mediawiki-extensions-CirrusSearch) | Wikimedia’s wrong-layout feature adds as-you-type alternatives and reports clicks on them. [Deployment write-up](https://diff.wikimedia.org/2026/06/11/do-what-i-mean-second-try-suggestions-for-wrong-keyboard-and-transliterated-search/) | I inspect the complete query and full-text search results before acceptance, after dismissal, and after simulated acceptance. |
| [Apache Solr](https://github.com/apache/solr) | Its spell checker can return a candidate query with matches for the client to run separately. [Spell checking guide](https://solr.apache.org/guide/solr/latest/query-guide/spell-checking.html#spellcheck-collate) | I check whether a plausible candidate raises the known guide and whether offering it respects a deliberate identifier lookup. |
| [Switch Please](https://github.com/marrakesh/switch-please#detection-quality) | The desktop tool evaluates both recovered layout mistakes and changes to correctly typed words. | I apply the same concern about false corrections to search offers and measure their effect on the ranked help results. |
