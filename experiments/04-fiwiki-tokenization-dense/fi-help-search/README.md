# Finnish help search with expanded BM25 and E5

I compared expanded keyword search and multilingual E5-small on Finnish LibreOffice Calc help. E5 put actionable instructions first for **10 of 17** tasks with a confirmed answer, compared with **7 of 17** for expanded BM25. Keyword search still won individual cases, and retaining the analyzers’ token caches reversed the latency comparison. I’d carry both systems into a pilot, with E5 as the challenger. [Results](results.json) · [Timing record](timings.json)

## The search decision

In the [Wikipedia experiment](../README.md), I measured whether search found an article chosen in advance. This follow-up asks a question that matters for a support portal. When someone describes a task in Finnish, does the first page tell them how to complete it? Using a keyword comparator that already handles word-form alternatives lets me test whether embeddings improve on that baseline.

I froze 40 articles from the Finnish Calc 26.2 help guide and authored 24 searches before running either system. The queries covered exact feature names, tasks phrased without the official term, confusable operations, and requests expected to lack an actionable answer in the collection. Nine Finnish-majority pages retained English fallback passages. Both methods received the same article titles and bodies and returned up to five articles.

- **Expanded BM25** ranks keyword matches on a lemmatized index. It searches each query token’s typed form and eligible Finnish dictionary forms. Each distinct token contributes the best score among its alternatives.
- **Multilingual E5-small** encodes each query and article passage as a vector, scores cosine similarity, and gives each article the score of its best passage.

Separate AI reviewers graded 208 query–article pairs without seeing the systems, ranks, or scores. I pooled both systems’ first five results with source hints supplied during task authoring. An article scored 2 if its instructions were actionable, 1 for partial help, and 0 if it offered no useful help for the task. A second AI pass agreed on 49 of 50 grades before I resolved the disagreement. [Protocol](PROTOCOL.md) · [Corpus](corpus-manifest.json) · [Finnish queries and English glosses](queries.json) · [Judgments](judgments.json) · [Second-pass review](judgment-audit.json)

## Relevance results

All six unsupported requests were checked separately against the full collection. One expected answerable task asked how to accept only whole numbers from 1 through 12. Both engines found partial instructions first. The page named the whole-number rule but omitted how to set the interval and bounds, so I report that task separately. The main comparison covers the 17 tasks with at least one judged actionable article. [Coverage check](results.json) · [Unsupported task review](scope.json)

| Measure across 17 tasks | Expanded BM25 | E5-small |
| --- | ---: | ---: |
| Actionable at rank 1 | 7/17 | **10/17** |
| Actionable in the first five | 12/17 | **15/17** |
| Mean nDCG@5 against the judged pool | 0.543 | **0.728** |

nDCG@5 gives more credit to helpful articles near the top. E5 scored higher on nine tasks, tied on four, and scored lower on four. The two systems each put a fully actionable article in the first five for four of the six rephrased tasks. The largest gap in that count was on confusable tasks, where E5 did so on six of six and BM25 on four. [Results by query group](results.json)

| Finnish search | Expanded BM25 | E5-small | English gloss |
| --- | --- | --- | --- |
| *Miten valitsen CSV-tuonnissa puolipisteen kenttäerottimeksi?* | Missed the importing guide in the first five | Importing guide at rank 1 | How do I choose a semicolon as the field delimiter when importing CSV? |
| *Kun vieritän pitkää listaa alaspäin, miten saan ylimmän rivin pysymään näkyvissä?* | Freeze-rows guide at rank 1 | Printed headings at rank 1, freeze-rows guide outside the first five | How do I keep the top row visible while scrolling down a long list? |

The CSV guide explains how to open the import settings and choose a separator. On the scrolling query, repeating a heading on paper fails to keep the row visible on screen. A mean score hides both user experiences. Both systems also missed the page on transposing rows and columns when the query described moving month labels from side by side to one below another. [CSV guide](https://help.libreoffice.org/26.2/fi/text/scalc/guide/csv_files.html) · [Freeze rows](https://help.libreoffice.org/26.2/fi/text/scalc/guide/line_fix.html) · [Repeated print headings](https://help.libreoffice.org/26.2/fi/text/scalc/guide/print_title_row.html) · [Transposing a range](https://help.libreoffice.org/26.2/fi/text/scalc/guide/table_rotate.html)

### When the collection has no actionable answer

Both systems showed a result on all six unsupported tasks. Expanded BM25 put an unhelpful page first in four cases, and E5 did so in two. The other first results offered partial help. When asked how to refresh a pivot table automatically every five minutes, E5 led with instructions for a manual refresh. In a help assistant, that passage would need to be presented as a manual option. Neither method used a rule for withholding a result. [Unsupported cases](scope.json) · [Manual refresh guide](https://help.libreoffice.org/26.2/fi/text/scalc/guide/datapilot_updatetable.html)

## Local operating cost

I measured warm, single-query search on Apple silicon. Each timing condition used 288 calls per method, including query processing, scoring and top-five selection. The retained-cache run primed the same 24 queries and recomputed the ranking each time.

| Local measure | Expanded BM25 | E5-small |
| --- | ---: | ---: |
| Query p95 with token caches cleared | 12.31 ms | 8.97 ms |
| Query p95 with token caches retained | 0.13 ms | 10.71 ms |
| Index build | 2.07 s | 2.34 s |
| Search index payload, uncompressed estimate | 49.8 kB | 82.2 kB |
| E5 model weights, separate from index | | 470.6 MB |

BM25 can reuse word analyses across calls. E5 still computes a query vector on every call. These costs describe the implementations and repeated queries in this run. Estimate latency and cache hit rates again on the target service and traffic mix. [Timing details](timings.json) · [Replay](REPRODUCE.md)

## What I would take into a pilot

I’d keep expanded BM25 as the baseline and pilot E5 on Finnish help tasks with plausible competing meanings. I’d carry the freeze-rows miss into the regression set and calibrate how the product handles queries with no qualified match on separate examples. Before changing the default, I’d want Finnish-speaking reviewers to judge fresh queries drawn from the target workflow and a service-level measurement of uncached and repeat-query latency.

The current evidence comes from one product version, authored queries, and AI-assisted judgments of entire pages. It supports an offline ranking comparison. The next gate is whether people can complete the task from the search result or the passage a help assistant actually shows. [Replay and evidence files](REPRODUCE.md)
