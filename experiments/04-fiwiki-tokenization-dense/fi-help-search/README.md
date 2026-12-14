# 04.1 · Evaluating Finnish help search for a release decision

How do I repeat column headers on every printed page? How do I keep the top row visible while scrolling? The two tasks need different instructions. In a test on **40 Finnish LibreOffice Calc help articles**, a search using the multilingual E5-small model put the printing guide first for both.

I ran 24 Finnish help tasks through E5 and **expanded BM25**, a keyword ranker that also searches for eligible dictionary headwords. Among the 17 tasks with a judged actionable answer, E5 put actionable help first for **10** and expanded BM25 for **7**. Both returned pages for all six tasks without an actionable answer in this collection. I’d keep expanded BM25 as the baseline for a pilot that checks both first-result usefulness and when to show a result. [Saved results](results.json) · [Original study 04](../README.md) · [All experiments](../../../README.md)

<a name="the-search-decision"></a>

## The printing and scrolling cases

| Finnish query | Expanded BM25 | E5-based search | English gloss |
| --- | --- | --- | --- |
| *Raportti jatkuu usealle sivulle. Miten saan sarakeotsikot toistumaan jokaisen tulostetun sivun yläreunassa?* | Print-heading guide at rank 3 | Print-heading guide at rank 1 | How do I repeat column headers on every printed page? |
| *Kun vieritän pitkää listaa alaspäin, miten saan ylimmän rivin pysymään näkyvissä?* | Freeze-rows guide at rank 1 | Print-heading guide at rank 1, freeze-rows guide outside the first five | How do I keep the top row visible while scrolling? |

I’d keep both queries in the regression set. A change that improves scrolling results also needs to preserve the correct procedure for printing. [Print query ranks](rankings.json#L591-L637) · [Scrolling query ranks](rankings.json#L297-L343)

### Where is “Freeze” in the Finnish menu?

The key word in the question is *vieritän* (“I scroll”). The keyword search put the right guide first. You could open each of the first five E5 results and still miss it. Reading the [Finnish guide](https://help.libreoffice.org/latest/fi/text/scalc/guide/line_fix.html) revealed a second problem. What do you select when the instructions name an English command and the menus are in Finnish?

The heading uses *lukitseminen* (“locking”). The explanation uses *kiinnittää* (“to pin”). The menu instruction switches to English and tells the reader to choose **View > Freeze Rows and Columns**. In LibreOffice 26.2, the [Finnish help translation](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/helpcontent2/source/text/scalc/guide.po#L7841-L7884) is blank for that step, but the Finnish interface has labels for both the [menu](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/officecfg/registry/data/org/openoffice/Office/UI.po#L27327-L27335) and the [command](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/officecfg/registry/data/org/openoffice/Office/UI.po#L629-L637).

**My proposed instructions for keeping the top row visible**

Why select row 2? Calc freezes the rows above the selection.

| Step | Finnish instructions | Literal English translation |
| --- | --- | --- |
| 1 | Valitse rivi 2. | Select row 2. |
| 2 | Valitse **Näytä > Kiinnitä rivit ja sarakkeet**. | Select **View > Pin rows and columns**. |
| 3 | Vieritä taulukkoa alaspäin ja tarkista, että rivi 1 pysyy näkyvissä. | Scroll down and check that row 1 stays visible. |

In step 2, *Kiinnitä rivit ja sarakkeet* means “Pin rows and columns.” If you’re using Calc in English, the command to look for is **View > Freeze Rows and Columns**.

The rankings alone can’t tell us whether the language switch affected search or made the instructions harder to follow. I’d test those questions separately.

- **Can readers finish the task?** Give Finnish speakers the same spreadsheet and either the current guide or the revision. Check whether they can keep the top row visible as they scroll to row 200 without coaching.
- **Does the guide move up in the results?** Translate only the English menu instruction in a copy of the article. Rerun the scrolling and printing queries with both search methods and compare the rankings with the original results.

## How I tested

I fixed the 40 articles and 24 tasks before retrieval. The tasks covered exact feature names, paraphrases, easily confused operations, and tasks I expected the collection to lack. The [original manifest](corpus-manifest.json) flags nine articles with English passages. The untranslated command in the scrolling guide is an additional example, so the flags don’t capture every language switch. Both rankers received the same titles and article text. [Frozen tasks](queries.json)

- **Expanded BM25.** I used PyOmorfi, a Finnish word analyzer, to index eligible **lemmas** (dictionary headwords) when its analyses agreed on one. Otherwise the index kept the **surface form**, the word as written after standardizing capitalization and equivalent Unicode characters. The query kept that normalized form and added eligible lemmas. For each distinct query word, an article got credit for its highest-scoring alternative. The ranker added those scores across query words. [Retrieval code](retrieve.py) · [PyOmorfi](https://pypi.org/project/pyomorfi/1.0.1/)
- **Dense retrieval with E5.** The model encoded the query and each passage as **embeddings**, or numerical vectors. The ranker used **cosine similarity**, which compares the directions of those vectors, and gave each article its highest passage score. [Model card at the tested revision](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

I combined each system’s first five results with candidate pages identified when writing the tasks. The AI review graded 208 task–article pairs using whole articles, with ranks, scores, and system names hidden. A grade of **2** meant enough information to complete the task, **1** meant partial help, and **0** meant no useful help. A second AI pass rechecked 50 pairs from six selected tasks and agreed on 49 before adjudication. The replay recalculates scores from these saved judgments. [Review criteria](PROTOCOL.md#relevance-review) · [Judgments](judgments.json) · [Second review](judgment-audit.json)

<a name="relevance-results"></a>

## Relevance and answerability

The table covers 17 of 24 tasks with a judged actionable article. Six tasks lacked an actionable article in the collection. The remaining task, E01, asked how to restrict input to whole numbers from 1 to 12. The closest page explained the whole-number setting without explaining the range. [Task wording](queries.json#L1-L10) · [Scope checks](scope.json)

| Measure on the 17 answerable tasks | Expanded BM25 | E5-based search |
| --- | ---: | ---: |
| Actionable help at rank 1 | 7/17 | 10/17 |
| Actionable help in the first five | 12/17 | 15/17 |
| Mean nDCG@5 | 0.543 | 0.728 |

**Normalized discounted cumulative gain at five (nDCG@5)** rewards useful pages near the top and compares the list with the best possible ordering of the judged pages for that task. E5 alone put actionable help first on six tasks. Expanded BM25 alone did so on three. Both succeeded on four and both missed on four. [Per-query grades and results](results.json)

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

In this recorded run, retaining the caches changed which setup had the lower 95th-percentile latency. BM25 could reuse the word analyses. E5 retained its tokenizer cache and still computed a query embedding on every call. The E5-small model weights occupied 470.6 MB separately from the search index. Both methods ran on the same 24 repeated queries with prebuilt indexes. [Timing record](timings.json) · [Replay instructions](REPRODUCE.md)

<a name="what-i-would-take-into-a-pilot"></a>

## What I’d test before choosing a default

In a pilot, I’d test both search setups on fresh help queries judged by Finnish-speaking reviewers. I’d keep the printing and scrolling pair and exact feature names in the regression set. I’d test a no-qualified-match rule on separate examples, including partial matches, and check that it still serves actionable help when available. I’d agree on relevance and latency targets before testing the service on representative traffic and cache conditions.

The study used one help collection and AI judgments of whole pages. A help assistant that shows or summarizes passages needs a separate check that those passages support the steps it presents. The source articles come from the LibreOffice Documentation Team’s Calc 26.2 Help, published by The Document Foundation. The replay guide credits the source and links its MPL-2.0 notice. [Sources and replay instructions](REPRODUCE.md)

Study 11 uses the Russian editions of the same Calc topics to test how keyboard-layout repair changes the help results. [Russian help search](../../11-ru-calc-keyboard-repair/README.md)
