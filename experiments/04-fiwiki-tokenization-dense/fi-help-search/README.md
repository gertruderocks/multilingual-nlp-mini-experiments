# 04.1 · Evaluating Finnish help search for a release decision

I asked how to keep the top row of a spreadsheet visible while scrolling. A search using the multilingual E5-small model put a guide to printing column headings first. When I asked how to repeat the headings on every printed page, E5 put the same guide first. This time it was right.

I compared E5 with **expanded BM25**, a keyword search method that also looks for dictionary forms of the words in a query. Both searched the same **40 Finnish LibreOffice Calc help articles**. AI reviewers found complete instructions for 17 of my 24 questions. E5 put a complete answer first for **10 of 17** and expanded BM25 for **7 of 17**.

Both methods returned results for all six questions designed to test gaps in the collection. I’d keep expanded BM25 as the baseline for a pilot with Finnish speakers and test when to flag an incomplete answer. [Saved results](results.json) · [Original study 04](../README.md) · [All experiments](../../../README.md)

<a name="the-search-decision"></a>

## The printing and scrolling cases

| Finnish query | Expanded BM25 | E5-based search | English gloss |
| --- | --- | --- | --- |
| *Raportti jatkuu usealle sivulle. Miten saan sarakeotsikot toistumaan jokaisen tulostetun sivun yläreunassa?* | Print-heading guide at rank 3 | Print-heading guide at rank 1 | How do I repeat column headers on every printed page? |
| *Kun vieritän pitkää listaa alaspäin, miten saan ylimmän rivin pysymään näkyvissä?* | Freeze-rows guide at rank 1 | Print-heading guide at rank 1, freeze-rows guide outside the first five | How do I keep the top row visible while scrolling? |

I’d keep both queries in the regression set. A change that improves scrolling results also needs to preserve the correct procedure for printing. [Print query ranks](rankings.json#L591-L637) · [Scrolling query ranks](rankings.json#L297-L343)

### Where is “Freeze” in the Finnish menu?

The clue in the scrolling question is *vieritän* (“I scroll”). Expanded BM25 put the right guide first. But step 2 of the [Finnish guide](https://help.libreoffice.org/26.2/fi/text/scalc/guide/line_fix.html) tells readers to choose **View > Freeze Rows and Columns**. What do they select if their menus are in Finnish?

The heading uses *lukitseminen* (“locking”). The first paragraph uses *kiinnittää* (“to pin”). Then the instructions switch to English. In LibreOffice 26.2, the [Finnish translation for step 2](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/helpcontent2/source/text/scalc/guide.po#L7877-L7884) is blank, even though the [View menu](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/officecfg/registry/data/org/openoffice/Office/UI.po#L27327-L27335) and [Freeze Rows and Columns command](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/officecfg/registry/data/org/openoffice/Office/UI.po#L629-L637) both have Finnish labels.

**Proposed revision for keeping the top row visible**

Calc freezes the rows above the selection. To keep just the top row visible, start with row 2.

| Step | Calc in Finnish | Calc in English |
| --- | --- | --- |
| 1 | Valitse rivi 2. | Select row 2. |
| 2 | Valitse **Näytä > Kiinnitä rivit ja sarakkeet**. | Select **View > Freeze Rows and Columns**. |
| 3 | Vieritä taulukkoa alaspäin ja tarkista, että rivi 1 pysyy näkyvissä. | Scroll down and check that row 1 stays visible. |

A literal Finnish translation of “Freeze” is [*Jäädytä*](https://www.sanakirja.org/search.php?id=52994&l2=3). Both LibreOffice Calc and Microsoft Excel use *Kiinnitä* (“Pin”) in Finnish. Calc’s *Kiinnitä rivit ja sarakkeet* literally means “Pin rows and columns.” Excel calls [Freeze Panes](https://support.microsoft.com/en-us/excel/get-started/freeze-panes-to-lock-rows-and-columns) [Kiinnitä ruudut](https://support.microsoft.com/fi-fi/excel/get-started/freeze-panes-to-lock-rows-and-columns). **Use the command readers see on screen.**

### Can readers find the guide by its Finnish command?

I tested the bookmark index in [Finnish Calc Help 26.2](https://help.libreoffice.org/26.2/fi/text/scalc/guide/line_fix.html) separately. In **Search in bookmarks for chosen module**, I typed `Kiinnitä`, the first word of the Finnish command. **No entries appeared.** I cleared the field and typed `freezing`. Six entries linked to the guide, including *freezing rows or columns*.

The [translation file](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/helpcontent2/source/text/scalc/guide.po#L7832-L7839) groups all eight index terms for this guide into one entry. Its Finnish translation is empty. I’d translate the terms, include the exact command *Kiinnitä rivit ja sarakkeet*, and repeat both searches to check whether readers can find the guide in either language.

The bookmark index played no part in the original rankings. Both methods searched [article titles and text](retrieve.py#L110-L128), so the untranslated index terms can’t explain why E5 missed the guide.

### How I’d test the revised instructions

- **Can readers follow the instructions?** Give Finnish speakers the same spreadsheet and either the current guide or the proposed revision. Compare how many can keep row 1 visible as they scroll to row 200 without help.
- **Does translating step 2 change the rankings?** Translate only that step in a test copy of the guide. Rebuild both search indexes and rerun the scrolling and printing questions. Compare each guide’s rank with the original results for its task.

### Proposed follow-up on Finnish search terms across spreadsheet apps

Would someone who usually works in Excel or Google Sheets find the Calc guide using familiar terms? [Google’s Finnish instructions](https://support.google.com/docs/answer/9060449?hl=fi-fi) use both *Lukitus* (“locking”) and *Lukitse* (“lock”). That gives me a third search term to test alongside Calc’s command and a literal translation.

| Finnish query | English gloss | Why test it? |
| --- | --- | --- |
| `Kiinnitä` | Pin | Calc and Excel use this verb in the Finnish command. |
| `Lukitse` | Lock | Google Sheets Help uses this verb, and the Calc guide’s heading uses the related noun *lukitseminen*. |
| `Jäädytä` | Freeze | A reader translating the English command literally might try this word. |

I’d run each term separately in the Finnish Calc 26.2 bookmark index and through both search methods on the original 40 articles. For the index, I’d record whether any entry links to the freezing guide. For each ranker, I’d record the guide’s position in the first five results or mark it absent. I’d also check for results about protecting cells from edits, a different meaning of “lock.”

To learn what readers actually type, I’d ask Finnish speakers who use each app to keep the top row visible in Calc as they scroll to row 200. Before showing them any of the three terms, I’d record their first query, whether they found the guide, and whether they completed the task without help.

The bookmark check above covered `Kiinnitä` and the English word `freezing`. The three Finnish queries and the reader test are proposed follow-ups, outside the original 24 questions.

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
