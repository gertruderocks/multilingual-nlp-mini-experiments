# 11 · Russian keyboard-layout errors in help search

A Russian help query can return pages while missing the word that identifies the task. I tested two triggers for repairing Russian text typed on a US keyboard layout. Checking for a missing word recovered two tasks that an empty-results-only trigger missed. Both searches returned exactly as many pages as before, and actionable help moved to first place. The broader rule also rewrote an intentional identifier and added an unrelated result. **I would hold silent rewriting and test an optional correction.**

## Why this matters for support search

Someone looking for CSV import help might type `CSV bvgjhn` after forgetting to switch from the US keyboard layout. Pressing those same letter keys on the Russian layout gives *импорт* (“import”). Search can already find pages through `CSV`. A results count says whether any words matched. It cannot show whether the reader found instructions for the task, or whether a rewrite changed a code the reader entered on purpose.

## Test design

I indexed the titles and bodies of 40 Russian LibreOffice Calc Help 26.2 pages. I reused the topic IDs from the Finnish help-search study and defined a separate set of tasks for this Russian evaluation. I used AI assistance to draft 16 support queries, then generated one damaged version per query by mapping a designated Cyrillic word to the equivalent US keys. Eight queries also contain intentional Latin-script terms such as `A1` or `CSV`. The 12 unchanged controls comprise eight clean help queries and four intents the collection is unlikely to cover, including a synthetic identifier lookup. I froze the source pages, test queries, and criteria before scoring. [Corpus manifest](corpus-manifest.json) · [Finnish help-search study](../04-fiwiki-tokenization-dense/fi-help-search/README.md) · [Frozen queries](queries.json) · [Protocol](PROTOCOL.md)

All policies use the same lexical ranker, BM25, to match normalized words as typed. One policy searches the input as typed. The other two use the same repair rule, with one checking only after an empty result list and the other checking even when pages match. Both require exactly one distinct eligible token. It must contain only ASCII letters, have zero documents containing it as typed, have at least one document containing its mapped Russian form, and fall outside the protected term list. The engine keeps the other terms and reranks the query. I also ran the intended queries as a reference. [Ranker and repair rule](retrieve.py)

AI reviewers graded 91 query–article pairs with the rankings, policy, and query damage hidden. An article counted as **actionable** if it gave enough instructions to complete the specified task. The reviewers also marked partial help and off-intent results. The pool included the first three results per policy and reference query, plus nominated source guides. A second AI pass agreed on 19 of 20 rechecked pairs. The pool had no article judged fully actionable for one task, grouping dates in a pivot table. The outcome table counts the other 15 damaged queries. [Assessment pool](assessment-pool.json) · [Judgments](judgments.json) · [Recheck and adjudication](judgment-audit.json)

## Results

| Query policy | Actionable result first | Actionable result in the first three |
| --- | ---: | ---: |
| Search the typed query | 11 of 15 | 12 of 15 |
| Repair only when the result list is empty | 12 of 15 | 13 of 15 |
| Check for a missing token even when there are results | 14 of 15 | 15 of 15 |
| Search the undamaged query for reference | 14 of 15 | 15 of 15 |

Among the 14 damaged queries with both a literal result and an actionable article in the pool, the top-three count rose from **12 of 14 to 14 of 14**. Two improved and 12 kept an actionable article in the first three. Both triggers recovered the one query that started with zero results. [Per-query ranks](rankings.json) · [Scored results](results.json)

### Two recoveries the result count missed

| Typed query | Intended wording | Matching pages before → after | First actionable result before → after |
| --- | --- | ---: | --- |
| `fdnjpfgjkytybt от A1` | *автозаполнение от A1* (“autofill starting at A1”) | 14 → 14 | Outside the first three → first |
| `ведущие yekb в числах` | *ведущие нули в числах* (“leading zeros in numbers”) | 40 → 40 | Outside the first three → first |

The first repair left the cell reference `A1` intact. In the second search, the word *в* (“in”) matched all 40 pages on its own. Restoring *нули* (“zeros”) changed their order even though the same number of pages matched.

### One token with two intended meanings

| Typed query | Reader’s intent | Effect of rewriting `bvgjhn` to *импорт* |
| --- | --- | --- |
| `CSV bvgjhn` | *CSV импорт* (“CSV import”) | The repair recovered the intended word. The actionable CSV import guide moved from first to second behind a guide judged to have partial import instructions. |
| `код bvgjhn` | Look up the literal code `bvgjhn` | The rewrite changed the identifier. A guide to importing dBASE files appeared in second place. All three results remained off-intent. |

The two cases test the same key sequence under different intents. The CSV example also separates faithful input repair from useful ranking. The recheck judged the partial CSV guide actionable. Adopting that judgment removes the first-position loss and leaves the top-three counts and decision unchanged. Across all 28 queries, eight off-intent query–article pairs newly appeared in the first three relative to literal search. Seven came from damaged queries and one came from the identifier control. [Adjudication and sensitivity check](judgment-audit.json) · [Scored results](results.json)

An exact-form constraint can also block a plausible repair. In the time-difference query (R07), `hfpybwf` mapped to *разница* (“difference”), a form absent from the index. The guide uses the genitive *разницы* in *Вычисление разницы во времени* (“Calculating a time difference”). The rule left the query as typed, and the other words put the actionable guide first. [Ranks and term evidence](rankings.json)

## Release decision

I required a paired gain and a net gain in actionable top-three results for damaged searches that already returned pages. I also required zero rewrites and zero new off-intent top-three results on the unchanged controls.

| Criterion for a broader trial | Observed result | Met |
| --- | --- | --- |
| At least one paired gain and one net gain over the empty-results trigger | Two gains and zero losses | Yes |
| Zero rewrites on unchanged queries | One of 12 rewritten | No |
| Zero new off-intent top-three results on unchanged queries | One new article on the same control | No |

For a support-search pilot, I would keep the typed query and its rankings as the default and offer the repaired query as something the reader can select. On fresh Russian support tasks and literal lookups, I would check which offered corrections lead to usable instructions, which suggestions target a deliberate identifier, and whether ignoring the suggestion preserves the original ranking. Russian-speaking reviewers would judge the task results independently before a deployment decision.

The fixture uses a small help collection, one layout mapping limited to letter keys, authored errors, and AI judgments. It keeps common terms such as *в*, so the split between empty and nonempty results depends on the ranker’s preprocessing. The identifier probe establishes a failure case. Estimating how often it occurs would require a representative sample of real support queries.

## Related work

Wikimedia’s Russian second-try suggestions inspired the study. The projects below informed the design comparison. All scores in this write-up come from the fixed Calc index. I designed the fixture to pair a task-level measure, usable instructions in the first three, with a check for unwanted changes to exact input.

| Project | What it evaluates or demonstrates | How 11 relates |
| --- | --- | --- |
| [CirrusSearch](https://github.com/wikimedia/mediawiki-extensions-CirrusSearch) | Wikimedia reports clicks on its as-you-type suggestions for wrong-layout Russian input. [Deployment write-up](https://diff.wikimedia.org/2026/06/11/do-what-i-mean-second-try-suggestions-for-wrong-keyboard-and-transliterated-search/) | I judged full-text help articles for the reader’s task after submitting a query. |
| [ruby-lang-correct](https://github.com/fuCtor/ruby-lang-correct#hints) | The library documents an autocomplete integration that uses a correction after the original query returns nothing. | I used that trigger as a policy baseline and held the token-repair rule and ranker fixed while testing an earlier trigger. |
| [Manticore GitHub Issue Search](https://github.com/manticoresoftware/manticore-github-issue-search/blob/a62a0248da47d70ee395283a1127d0c7a51aa91a/app/src/lib/Manticore.php) | The demo includes Russian-layout handling in fuzzy issue search. | The Calc fixture gives a search team paired inputs, relevance judgments, and criteria for deciding when to try a repair. |

Barnes, Joshi, and Sawaf studied keyboard-layout errors in cross-border e-commerce search. Their end-to-end analysis counted transitions between empty and nonempty result lists and identified relevance when both lists are nonempty as a follow-up question. This small help-search study examines that case directly. It measures a different task with a different corpus and evaluation. [Correcting Keyboard Layout Errors and Homoglyphs in Queries](https://aclanthology.org/D14-1068/)

## Reproduce the run

The replay rebuilds the versioned help collection, verifies the source hashes, and regenerates the rankings and scores from the saved judgments. The help articles are by the LibreOffice Documentation Team and published by The Document Foundation. [Replay instructions](REPRODUCE.md) · [LibreOffice source and license notice](https://help.libreoffice.org/26.2/ru/text/scalc/guide/csv_files.html)
