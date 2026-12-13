# 11 · Russian keyboard-layout errors in help search

A Russian help query can contain a keyboard-layout error and still return pages. I tested whether a search engine should look for a mistyped word even when other words in the query already match. On 15 damaged searches with a confirmed actionable article, the broader repair put one in the first three results for **15 of 15**, compared with **13 of 15** for repair triggered only by an empty result list. It also changed an intentional code in an unchanged query and introduced an off-intent result. The broader rule failed the study’s release check.

## Why this matters for support search

Someone looking for CSV import help might type `CSV bvgjhn` after forgetting to switch from the US keyboard layout. Pressing those same letter keys on the Russian layout gives *импорт* (“import”). Search can already find pages through `CSV`, so the results list alone gives no indication that it missed a word. The same Latin letters can also be an identifier the reader typed deliberately. A support search team needs to measure both effects before enabling automatic rewriting.

Wikimedia’s Russian wrong-keyboard suggestion was the starting point for the question. I built a separate full-text help fixture and compared two triggers for the same token replacement, with deliberate tests of unchanged inputs. [Wikimedia’s second-try suggestions](https://diff.wikimedia.org/2026/06/11/do-what-i-mean-second-try-suggestions-for-wrong-keyboard-and-transliterated-search/)

## Test design

I indexed the titles and bodies of 40 Russian LibreOffice Calc Help 26.2 pages. The topic IDs match the Finnish help-search study. This run uses a Russian-only query fixture. It has 16 authored support tasks in which one Cyrillic word was deliberately typed on the US layout. Eight queries also contain intentional Latin-script terms such as `A1` or `CSV`. The 12 unchanged controls include eight clean help queries and four intents the collection is unlikely to cover, including a deliberately constructed literal-code lookup. The source pages, test queries, and release criteria were frozen before scoring. [Corpus manifest](corpus-manifest.json) · [Finnish help-search study](../04-fiwiki-tokenization-dense/fi-help-search/README.md) · [Frozen queries](queries.json) · [Protocol](PROTOCOL.md)

All policies use the same surface-form BM25 index. The two repair policies replace a token only if exactly one token qualifies. It must contain only ASCII letters, have no exact match in the index, map to a Russian token that does match, and fall outside the protected term list. The engine keeps the other words and reranks the query. The table below includes the undamaged queries as a reference for what the same ranker can do with the intended input.

AI reviewers graded 91 query–article pairs with the rankings, policy, and query damage hidden. They used article instructions to distinguish actionable help, partial help, and off-intent results. The pool included the first three results per policy and reference query, plus nominated source guides. A second pass agreed on 19 of 20 checked pairs. One damaged task, grouping dates in a pivot table, had no article judged fully actionable in the pool and is reported separately. [Assessment pool](assessment-pool.json) · [Judgments](judgments.json) · [Recheck and adjudication](judgment-audit.json)

## Results

| Query policy | Actionable result first | Actionable result in the first three |
| --- | ---: | ---: |
| Search the typed query | 11 of 15 | 12 of 15 |
| Repair only when the result list is empty | 12 of 15 | 13 of 15 |
| Check for a missing token even when there are results | 14 of 15 | 15 of 15 |
| Search the undamaged query for reference | 14 of 15 | 15 of 15 |

Among the 14 answerable damaged queries that already returned results, the missing-token rule moved two from having no actionable article in the first three to having one. The other 12 kept an actionable article in the first three. One more damaged query returned zero results and was recovered by both repair triggers. [Per-query ranks](rankings.json) · [Scored results](results.json)

| Typed query | Intended task | What changed with the missing-token rule |
| --- | --- | --- |
| `fdnjpfgjkytybt от A1` | *автозаполнение от A1* (“autofill starting at A1”) | Literal search returned 14 pages without actionable help in the first three. Repair kept `A1` and put the autofill guide first. |
| `ведущие yekb в числах` | *ведущие нули в числах* (“leading zeros in numbers”) | The word *в* (“in”) matched all 40 pages. Repairing *нули* (“zeros”) moved the leading-zero guide into first place. |
| `код bvgjhn` | Look up the literal code `bvgjhn` | The rule changed the code to *импорт* (“import”) and added a dBASE guide to the first three results. This control was deliberately constructed around that ambiguity. |

Moving an actionable article up and preserving the rest of the result list are separate outcomes. On `CSV bvgjhn`, the repair correctly recovered *импорт* but moved the actionable CSV import guide from first to second, behind a guide with only partial import instructions. A second reviewer considered the partial guide actionable. Using that grade removes the first-position loss and leaves the top-three counts and release decision unchanged. Across all 28 inputs, the rule added eight off-intent query–article appearances to the first three, including the one on the literal-code control. [Adjudication and sensitivity check](judgment-audit.json) · [Scored results](results.json)

## Release decision

The broader trigger met the recovery criterion and failed both control criteria. It rewrote one of 12 unchanged queries and added an off-intent article to that query’s first three results. A next test could keep the typed results visible and offer the corrected query as a suggestion. It should use fresh Russian support intents and literal identifiers, with independent human judgments before a deployment decision.

The fixture isolates one source of input damage. It uses a small, versioned help collection, one layout mapping limited to letter keys, authored queries, and AI-assisted judgments. The rate of empty results depends in part on this BM25 setup, which keeps common words such as *в*. The results establish which cases improved or failed in this run. Estimating how often either outcome occurs would require a representative query sample.

## Reproduce the run

The replay rebuilds the versioned help collection, verifies the source hashes, and regenerates the rankings and scores from the saved judgments. The help articles are by the LibreOffice Documentation Team and published by The Document Foundation. [Replay instructions](REPRODUCE.md) · [LibreOffice source and licence notice](https://help.libreoffice.org/26.2/ru/text/scalc/guide/csv_files.html)
