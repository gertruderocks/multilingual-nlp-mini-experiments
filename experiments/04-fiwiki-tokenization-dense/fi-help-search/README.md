# 04.1 · Evaluating Finnish help search for a release decision

Search needs to recognize the operation a reader is trying to perform. In a Finnish spreadsheet help test, a search setup using multilingual E5-small put the same guide first for two tasks. The guide answered one question and covered the wrong feature for the other. I’d use expanded BM25 as the baseline and test the E5-based search setup on representative help queries before choosing a default.

[Original study 04](../README.md) · [All experiments](../../../README.md)

<a name="the-search-decision"></a>

## The printing and scrolling cases

| Finnish query | Expanded BM25 | E5-based search | English gloss |
| --- | --- | --- | --- |
| *Raportti jatkuu usealle sivulle. Miten saan sarakeotsikot toistumaan jokaisen tulostetun sivun yläreunassa?* | Print-heading guide at rank 3 | Print-heading guide at rank 1 | How do I repeat column headers on every printed page? |
| *Kun vieritän pitkää listaa alaspäin, miten saan ylimmän rivin pysymään näkyvissä?* | Freeze-rows guide at rank 1 | Print-heading guide at rank 1, freeze-rows guide outside the first five | How do I keep the top row visible while scrolling? |

I’d keep both queries in the regression set. A change that improves scrolling results also needs to preserve the correct procedure for printing. [Print query ranks](rankings.json#L591-L637) · [Scrolling query ranks](rankings.json#L297-L343)

## How I tested

I froze 40 articles from LibreOffice Calc 26.2 Help and authored 24 Finnish queries covering exact feature names, everyday paraphrases, easily confused operations, and tasks the collection might lack instructions for. Nine Finnish-majority articles retained English fallback text. Both rankers received the same titles and article text. In the lexical setup, I indexed words by their **lemma** (dictionary headword) when the analyzer and filter yielded a single eligible lemma. Otherwise I kept the case-folded surface form. At query time, I used BM25, a lexical ranking method, to score the typed form and eligible candidate lemmas. It took the best score among a query token’s alternatives and added those scores across tokens. In the dense setup, multilingual E5-small encoded queries and passages as **embeddings**, or numerical vectors. The ranker gave each article its highest passage score by cosine similarity.

I pooled each system’s first five results with candidate source pages identified when writing the tasks. AI reviewers graded whole articles with ranks, scores, and system identities hidden. A grade of **2** meant enough information to complete the task, **1** meant partial help, and **0** meant no useful help. A second AI review agreed on 49 of 50 grades it rechecked before I resolved the disagreement. The pool contained 208 judgments. [Corpus and protocol](PROTOCOL.md) · [Judgments](judgments.json) · [Second review](judgment-audit.json)

<a name="relevance-results"></a>

## Relevance and answerability

The table covers 17 of 24 tasks with a judged actionable article. Six tasks lacked an actionable article in the collection. On the remaining task, both systems found a page that explained the whole-number input rule and left the range unspecified.

| Measure on the 17 answerable tasks | Expanded BM25 | E5-based search |
| --- | ---: | ---: |
| Actionable help at rank 1 | 7/17 | 10/17 |
| Actionable help in the first five | 12/17 | 15/17 |
| Mean nDCG@5 | 0.543 | 0.728 |

Normalized discounted cumulative gain at five (**nDCG@5**) gives more credit to relevant pages near the top, relative to the best ordering of the judged pages. The E5-based ranker alone put actionable help first on six tasks. Expanded BM25 alone did so on three. Both succeeded on four and both missed on four. [Per-query grades and results](results.json)

<a name="when-the-collection-has-no-actionable-answer"></a>

### Unsupported tasks

Both systems returned pages for all six unsupported tasks. When asked to refresh a pivot table automatically every five minutes, the E5-based ranker put the manual refresh guide first with a cosine similarity score of **0.885621**. The same ranker’s actionable CSV result scored **0.862599** on a query about selecting a semicolon delimiter. In this run, a single minimum score that kept the useful CSV result would also keep the partial refresh result. [Pivot refresh ranks](rankings.json#L934-L979) · [CSV ranks](rankings.json#L199-L245) · [Collection coverage checks](scope.json)

<a name="local-operating-cost"></a>

## Operating cost

I timed search in process on Apple silicon, with warm processes and 288 single-query calls per method in each condition. Each call recomputed its ranking.

| Query latency at the 95th percentile | Expanded BM25 | E5-based search |
| --- | ---: | ---: |
| Analyzer and tokenizer caches cleared before each call | 12.31 ms | 8.97 ms |
| Caches primed and retained for the same 24 queries | 0.13 ms | 10.71 ms |

Retaining the caches reversed the local latency comparison. The BM25 setup reused Finnish morphological analyses. The dense setup retained its tokenizer cache and still computed a query embedding on every call. The E5-small model weights file occupied 470.6 MB separately from the search index. [Timing record](timings.json) · [Replay instructions](REPRODUCE.md)

<a name="what-i-would-take-into-a-pilot"></a>

## What I’d test before choosing a default

In a pilot, I’d test both search setups on fresh help queries judged by Finnish-speaking reviewers. I’d keep the printing and scrolling pair and exact feature names in the regression set. I’d test a no-qualified-match rule on separate examples, including partial matches, and check that it still serves actionable help when available. I’d agree on relevance and latency targets before testing the service on representative traffic and cache conditions.

The study used one help collection and AI-assisted judgments of whole pages. A help assistant that shows or summarizes passages needs a separate check that the passages support the steps it presents. [Inputs and replay instructions](REPRODUCE.md)

Study 11 uses the Russian editions of the same Calc topics to test how keyboard-layout repair changes the help results. [Russian help search](../../11-ru-calc-keyboard-repair/README.md)
