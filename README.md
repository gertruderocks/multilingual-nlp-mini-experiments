# Multilingual NLP mini-experiments

Can readers find the right instructions and follow them? I test search and support systems in Finnish, Estonian, Russian, and Dutch. The studies include test cases, code, saved results, and instructions for repeating the checks.

## Start here

- **[Keep the top row visible in LibreOffice Calc](experiments/04-fiwiki-tokenization-dense/fi-help-search/README.md#the-printing-and-scrolling-cases)** · [PDF, 3 pages](experiments/04-fiwiki-tokenization-dense/fi-help-search/Meghan-MacKrell-Calc-Guide.pdf)  
  I checked the Finnish menu in Calc and rewrote an untranslated step. The guide explains why you select row 2 to keep row 1 visible.
- **[When Finnish word endings complicate search](experiments/04-fiwiki-tokenization-dense/README.md)** · [PDF, 5 pages](experiments/04-fiwiki-tokenization-dense/Meghan-MacKrell-Finnish-Search.pdf)  
  I compared four search methods on 576 articles. A Finnish word from a phrase about making hay led to a word processor. The search found the assigned article but missed the meaning of the phrase.
- **[Should a training portal expand a search for “webinar”?](experiments/10-estonian-search-alias/README.md)**  
  A proposed change helped two guides rank first in a mock Estonian portal. It also added an unrelated result to a spelling lookup. I explain why I’d hold it back.

[Finnish studies](#finnish-studies) · [Estonian studies](#estonian-studies) · [Comparative studies](#comparative-studies) · [Russian studies](#russian-studies) · [Dutch and Finnish travel support](#dutch-and-finnish-travel-support) · [Dutch hotel search](#dutch-hotel-search) · [Next studies](#next-studies)

## Finnish studies

### How the studies connect

A search for *ruuassa* (“in the food”) can miss an article that uses *ruoka* (“food”). *Ruuassa* is the inflected surface form and *ruoka* is the lemma (dictionary headword). I used BM25, a keyword-ranking method, to compare surface forms, lemmatized words, and queries expanded with candidate lemmas. I also tested dense retrieval using multilingual E5-small to encode queries and passages as vectors. These retrieval studies shared a collection of 576 Finnish Wikipedia articles. The analyzer study used a separate set of annotated Finnish words to trace which lemmas the search filter kept.

| Published experiment | What I tested | What I found |
| --- | --- | --- |
| [01 · Surface-form and lemmatized search](experiments/01-fiwiki-retrieval/README.md) | I compared matching surface forms with lemmatization at indexing and query time. | In the 20 inflected searches, the query form was absent from the assigned article by design. Surface-form BM25 missed all 20 targets. Lemmatized BM25 put the target in the first ten for **12 of 20 searches**. |
| [02 · Query expansion for ambiguous words](experiments/02-fiwiki-query-expansion/README.md) | I kept the index fixed and added eligible candidate lemmas alongside the typed form. | All **eight** previously missed targets reached the first ten, as did all four targets from fresh searches. A first-pass review labeled **23 of 46** additions off-topic across the eight original misses. |
| [03 · Comparing two Finnish morphological analyzers](experiments/03-finnish-analyzers/README.md) | I checked which candidate lemmas the filter accepted from PyVoikko and PyOmorfi for 60 words. | The filter skipped PyVoikko entries that also listed the parts of a compound. In a check of the saved output, retaining the whole-word lemma would raise the count of expected forms retained from **40 to 57 of 60**. |
| [04 · Finnish tokenization and retrieval](experiments/04-fiwiki-tokenization-dense/README.md) | I compared FinBERT and E5-small subword tokenization, then tested dense retrieval against the lexical baselines. | The dense ranker placed the target in the first ten for **19 of 20** inflected searches. The original lemmatized BM25 run did so for **12 of 20**. |

### What the results show together

The post-run comparison in 04 uses the same 20 inflected searches. Expanded BM25 from 02 put the target among the first ten results in **20 of 20 searches**. The dense ranker did so in **19 of 20** and scored higher on **mean reciprocal rank at ten (MRR@10)** (0.842 versus 0.810), which gives more credit to targets near the top. For *liikkeessä* (“in motion”), lemmatized BM25 left *Liike* unranked. Expansion moved it to fifth, and the dense ranker put it 25th. [Post-run comparison](experiments/04-fiwiki-tokenization-dense/README.md#context-from-experiment-2)

These ranks track pages chosen in advance. Some target pages cover a different meaning from the source sentence, as with the word processor page *Teko*. Experiment 02 assessed the relevance of other returned pages with first-pass model labels. [What the ranks measure](experiments/04-fiwiki-tokenization-dense/README.md#what-the-ranks-measure) · [Relevance review](experiments/02-fiwiki-query-expansion/README.md#relevance-of-the-top-ten)

In [study 04.1 on Finnish Help search](experiments/04-fiwiki-tokenization-dense/fi-help-search/SEARCH-STUDY.md), I tested 24 tasks against 40 LibreOffice Calc Help articles. AI reviewers found complete instructions for 17 tasks. One task had only partial instructions, and six tested gaps in the collection. Of the 17 tasks with complete instructions, E5-based search put a complete answer first for 10 and expanded BM25 did so for seven.

One result led to a separate [bilingual writing sample](experiments/04-fiwiki-tokenization-dense/fi-help-search/README.md#the-printing-and-scrolling-cases). The guide explained how to keep headings visible while scrolling, but the Finnish text switched to English at the menu command. I checked the label in Calc 26.2 and rewrote the steps.

<a name="estonian-study"></a>

## Estonian studies

The Wikipedia studies start with 99 Estonian article openings. I used the Estonian Dependency Treebank for attested word forms in 05–07 and added four articles for the paired searches in 07. In 09, I documented alternative wording for matched queries. In 10, I tested a search alias in a mock training portal and replayed a known miss on the 09 Wikipedia index. [Estonian Dependency Treebank](https://universaldependencies.org/treebanks/et_edt/index.html)

| Experiment | What I tested | What I found |
| --- | --- | --- |
| [05 · Surface-form and lemmatized search](experiments/05-etwiki-retrieval/README.md) | I compared surface-form and lemmatized BM25 for 12 Estonian inessive queries, forms that express meanings such as “in.” | Lemmatized BM25 put **11 of 12** targets in the first ten. Vabamorf proposed two distinct lemmas for *lörtsis*, so the search kept the typed form and missed *Lörts*. |
| [06 · Query expansion for ambiguous words](experiments/06-etwiki-query-expansion/README.md) | On the same index, I expanded each query to include the typed form and eligible candidate lemmas. | Expansion put *Lörts* first after the original search missed it. Two of three fresh targets also ranked first. A first-pass review found 10 off-topic additions across the fresh searches. |
| [07 · Regression checks for paired Estonian query forms](experiments/07-etwiki-illatives/README.md) | I compared short and long illative variants, which express meanings such as “into,” on a fixed article collection. | Both forms in all **five pairs** mapped to the same lemma and produced the same target rank. Four targets ranked first and one second. The saved results capture both pair agreement and individual ranks for future regression checks. |
| [09 · Wording changes in Estonian search](experiments/09-etwiki-wording/README.md) | I changed one word per query while keeping the intended article and the rest of the query fixed. | In ten new intents, seven alternative wordings kept the intended page first and **three returned zero results**. In the pilot, the Booking.com page stayed first even when the changed booking verb was absent from the index. |
| [10 · Release review of an Estonian search alias](experiments/10-estonian-search-alias/README.md) | I tested a one-way alias for a webinar spelling and checked intended ranks and newly added results. | Two mock training guides rose from third to first. A spelling lookup gained an irrelevant registration guide even though the glossary stayed first, so the alias **failed the release check**. |

In 06.1, I tested whether adding a context word to an ambiguous query helps and what happens when the search requires that word group. A context word taken from the *Aasta* article moved it to second. The stricter rule excluded the intended slush and snow articles on two other queries. [06.1 · When context words help Estonian query expansion](experiments/06-etwiki-query-expansion/context-queries/README.md)

## Comparative studies

In 08, I tested two tokenizers on 32 Finnish and Estonian noun pairs. Both assigned two tokens to *juunis* (“in June”) and *rannas* (“at the beach”). For each word, one tokenizer split the ending into its own token and the other kept it with part of the stem. Four forms had overlapping character spans in one tokenizer, so I kept their token counts and left their suffix alignment unclassified. [08 · Finnish and Estonian tokenization](experiments/08-fi-et-tokenization/README.md)

## Russian studies

In 11, I compared two triggers for repairing Russian text typed on a US keyboard layout. Two Calc help searches moved actionable instructions to first place while returning the same number of pages. The broader rule also rewrote a literal code and failed the release check. [11 · Russian keyboard-layout errors in help search](experiments/11-ru-calc-keyboard-repair/README.md)

The study reuses the Calc topics from the Finnish help-search evaluation in 04.1 and tests for unintended changes to exact input, as in the Estonian alias evaluation in 10. [Finnish Help search study](experiments/04-fiwiki-tokenization-dense/fi-help-search/SEARCH-STUDY.md) · [Estonian alias release decision](experiments/10-estonian-search-alias/README.md#release-decision)

In 12, I tested offering a correction while keeping the typed query and rankings available. The code-prefix guard kept both guide recoveries from the broader trigger and blocked two of five false offers. Three literal lookups still received a misleading offer, so the policy failed the release check. [12 · Optional keyboard correction](experiments/12-ru-optional-keyboard-repair/README.md)

## Dutch and Finnish travel support

In 13, I tested whether the same fictional rental reservation received the correct policy and decision in Dutch and Finnish. Both languages could agree on the wrong branch’s policy. Filtering by the supplied booking details improved paired correctness from two of eight to eight of eight complete reservations at the frozen ranking settings. [13 · Finding the right car rental policy in Dutch and Finnish](experiments/13-nl-fi-rental-policy/README.md)

In 13.1, two rules apply to the same fictional reservation, one for the rental payment and one for the deposit. The localized-text check blocked eight answers from contradictory or incomplete text in the selected clause, yet two answers still used the wrong charge. A post-run audit separates purpose lookup from evidence wording and shows that the checker can accept an obsolete quote. [13.1 · Rental payment or deposit](experiments/13-nl-fi-rental-policy/clause-check/README.md)

## Dutch hotel search

In 14, I tested whether Dutch hotel search honors required and excluded amenities. Filtering only the first two candidates hid every verified match on three of 20 supported requests. Filtering the first three candidates returned an eligible first result on all 20 and kept 24 of the 40 eligible result slots across those requests. The study distinguishes a shortlist with no eligible results from a fully checked cohort with no verified match. [14 · Dutch hotel search with required and excluded amenities](experiments/14-nl-amenity-search/README.md)

In 14.1, I tested whether Dutch free text triggers the intended bathroom filter using 32 new requests and documented evidence for 16 room types. Both phrase parsers asked for clarification on all 16 requests labeled as hard requirements or exclusions. The expansion correctly recognized one request that made a private bathroom optional. I would defer a trial of hard bathroom filters on free text. [14.1 · When should Dutch hotel search apply a bathroom filter?](experiments/14.1-nl-bathroom-evidence/README.md)

## Next studies

### Russian queries and Finnish help

I’d like to test whether Russian queries can retrieve the matching guide from Finnish Calc help. I would compare multilingual retrieval with translation followed by keyword search on version-matched topics.

### Estonian follow-up

I’d like to test a narrower alias on fresh queries with independent relevance judgments. Those cases would include both training tasks and searches for exact words or titles. [Release decision in 10](experiments/10-estonian-search-alias/README.md#release-decision)

### Finnish follow-up ideas

- **Retain compound lemmas.** On fresh compound searches, compare the original filter with one that keeps PyVoikko’s whole-word lemma and leaves the compound components out of the candidate terms. Hold the analyzer, index, and ranking method fixed. Check which targets move up and what else appears. [Compound audit in 03](experiments/03-finnish-analyzers/README.md#what-the-compound-audit-found)
- **Reduce off-topic expansion.** Test whether giving less weight to added name readings helps when the reader means a common noun, as in the *Unionissa* example. Include searches where a name is the intended match to see what the change costs. [Worked example in 02](experiments/02-fiwiki-query-expansion/README.md#one-search-two-rules)
