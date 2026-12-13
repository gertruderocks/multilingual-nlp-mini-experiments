# Multilingual NLP mini-experiments

I build small, reproducible evaluations of multilingual search and other NLP tasks. I publish the test inputs, scoring code, individual results, and replay instructions so readers can see where a method helped and where it failed. The series covers Finnish and Estonian search and compares how tokenizers split words in both languages.

[Finnish studies](#finnish-studies) · [Estonian studies](#estonian-studies) · [Comparative studies](#comparative-studies) · [Next studies](#next-studies)

## Finnish studies

### How the studies connect

A search for *ruuassa* (“in the food”) can miss an article that uses *ruoka* (“food”). I tested whether matching dictionary forms or trying several forms of the search word helps. I also tested E5, a model that represents the query and article passages as lists of numbers and lets the search score their similarity. These three experiments used the same collection of 576 Finnish Wikipedia articles. The analyzer study used a separate set of annotated Finnish words to trace which dictionary forms my code kept before search.

| Published experiment | What I tested | What I found |
| --- | --- | --- |
| [01 · Exact-word and dictionary-form search](experiments/01-fiwiki-retrieval/README.md) | I compared exact-word matching with using dictionary forms in both the query and the article index. | In the 20 inflected searches, the query word was absent from the assigned article by design. Exact-word matching missed all 20 targets. Dictionary-form matching put the target in the first ten results in **12 of 20 searches**. |
| [02 · Query expansion for ambiguous words](experiments/02-fiwiki-query-expansion/README.md) | I kept the article index fixed and tried the original search word plus its possible whole-word dictionary forms. | All **eight** previously missed targets reached the first ten, as did all four targets from fresh searches. A first-pass review labeled **23 of 46** additions off-topic across the eight original misses. |
| [03 · Comparing two Finnish word analyzers](experiments/03-finnish-analyzers/README.md) | I checked which dictionary forms my code accepted from PyVoikko and PyOmorfi for 60 words. | The filter skipped PyVoikko entries that also listed the parts of a compound. In a check of the saved output, keeping the whole form would raise the count of expected forms retained from **40 to 57 of 60**. |
| [04 · Finnish tokenization and retrieval](experiments/04-fiwiki-tokenization-dense/README.md) | I compared how FinBERT and E5 split Finnish words, then tested E5 retrieval against the original BM25 keyword runs. | E5 placed the target in the first ten for **19 of 20** inflected searches. The original dictionary-form BM25 run did so for **12 of 20**. |

### What the results show together

The post-run comparison in 04 uses the same 20 inflected searches. Expanded BM25 from 02 put the target among the first ten results in **20 of 20 searches**. E5 did so in **19 of 20** and scored higher on **MRR@10** (0.842 versus 0.810), a measure that gives more credit to targets near the top. For *liikkeessä* (“in motion”), the original dictionary-form search left *Liike* unranked. Expansion moved it to fifth, and E5 put it 25th. [Post-run comparison](experiments/04-fiwiki-tokenization-dense/README.md#context-from-experiment-2)

These ranks track pages chosen in advance. Some target pages cover a different meaning from the source sentence, as with the word processor page *Teko*. Experiment 02 assessed the relevance of other returned pages with first-pass model labels. [What the ranks measure](experiments/04-fiwiki-tokenization-dense/README.md#what-the-ranks-measure) · [Relevance review](experiments/02-fiwiki-query-expansion/README.md#relevance-of-the-top-ten)

In study 04.1, I compared expanded BM25 with a dense search setup that uses E5-small on 24 Finnish Calc help tasks. Among 17 tasks with a judged actionable answer, the E5-based setup put one first for 10 and expanded BM25 did so for seven. The study also measures the cost of both ranking methods and examines six tasks the collection could not answer. [04.1 · Finnish help search](experiments/04-fiwiki-tokenization-dense/fi-help-search/README.md)

<a name="estonian-study"></a>

## Estonian studies

In studies 05–07 and 09, I started with 99 Estonian Wikipedia article leads. I used the Estonian Dependency Treebank for attested word forms in 05–07 and documented wording alternatives for the matched queries in 09. In 10, I tested a search alias in a mock training portal and replayed a known miss on the 09 Wikipedia index. [Estonian Dependency Treebank](https://universaldependencies.org/treebanks/et_edt/index.html)

| Experiment | What I tested | What I found |
| --- | --- | --- |
| [05 · Exact-word and dictionary-form search](experiments/05-etwiki-retrieval/README.md) | I compared exact-word search with dictionary-form search for 12 inflected queries. | Dictionary-form search put **11 of 12** targets in the first ten. Vabamorf returned two readings for *lörtsis*, so the search kept the typed word and missed *Lörts*. |
| [06 · Query expansion for ambiguous words](experiments/06-etwiki-query-expansion/README.md) | On the same index, I searched the typed word and its candidate dictionary forms. | Expansion put *Lörts* first after the original search missed it. Two of three fresh targets also ranked first. A first-pass review found 10 off-topic additions across the fresh searches. |
| [07 · Short and long word forms](experiments/07-etwiki-illatives/README.md) | I tested two documented grammatical forms per article on the same index. | Both forms in all **five pairs** produced the same dictionary search term and the same target rank. Exact-word search found the intended page in one of ten searches. |
| [09 · Wording changes in Estonian search](experiments/09-etwiki-wording/README.md) | I changed one word per query while keeping the intended article and the rest of the query fixed. | In ten new intents, seven alternative wordings kept the intended page first and **three returned zero results**. In the pilot, the Booking.com page stayed first even when the changed booking verb was absent from the index. |
| [10 · Release review of an Estonian search alias](experiments/10-estonian-search-alias/README.md) | I tested a one-way alias for a webinar spelling and checked intended ranks and newly added results. | Two mock training guides rose from third to first. A spelling lookup gained an irrelevant registration guide even though the glossary stayed first, so the alias **failed the release check**. |

In 06.1, I tested whether adding a context word to an ambiguous query helps and what happens when the search requires that word group. A context word taken from the *Aasta* article moved it to second. The stricter rule excluded the intended slush and snow articles on two other queries. [06.1 · When context words help Estonian query expansion](experiments/06-etwiki-query-expansion/context-queries/README.md)

## Comparative studies

[08 · Finnish and Estonian tokenization](experiments/08-fi-et-tokenization/README.md) tested two tokenizers on 32 word pairs. For two Estonian words, both tokenizers returned two pieces and split them differently at the grammatical ending. The study shows why a review of tokenizer changes should record the pieces and where they begin as well as the counts.

## Next studies

### Estonian follow-up

I’d like to test a narrower alias on fresh queries with independent relevance judgments. Those cases would include both training tasks and searches for exact words or titles. [Release decision in 10](experiments/10-estonian-search-alias/README.md#release-decision)

### Finnish follow-up ideas

I can return to any of these as a separate mini-experiment.

- **Keep full compound forms.** On fresh compound searches, compare the original filter with one that keeps PyVoikko’s full dictionary form and leaves out the parts. Hold the analyzer, index, and ranking method fixed. Check which targets move up and what else appears. [Compound audit in 03](experiments/03-finnish-analyzers/README.md#what-the-compound-audit-found)
- **Reduce off-topic expansion.** Test whether giving less weight to added name readings helps when the reader means a common noun, as in the *Unionissa* example. Include searches where a name is the intended match to see what the change costs. [Worked example in 02](experiments/02-fiwiki-query-expansion/README.md#one-search-two-rules)
