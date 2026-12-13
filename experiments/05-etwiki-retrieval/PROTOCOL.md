<a name="mini-experiment-5-protocol--estonian-word-forms-and-search"></a>

# Mini-experiment 05 protocol · Estonian word forms and search

I froze the article collection, sense decisions, and query set before scoring either search method. Candidate preparation and the analyzer check ran before the ranking test. [Sense decisions](sense-reviews.json) · [Frozen manifest](fixture.json)

## Question and scope

Can lemmatization recover an Estonian article when the reader types an inflected form of its title that means “in”? Here lemmatization maps a word form to its lemma, typically the dictionary headword. The **inessive** is the grammatical case used for these “in” forms. Compare surface-form BM25 with lemmatized BM25 on a fixed collection. Reuse the three query conditions and target-rank measures from the first Finnish experiment. [Finnish comparison](../01-fiwiki-retrieval/README.md#design)

Use 12 distinct target articles as the pilot goal, with six queries that add *-s* directly to the lemma and six in which other letters change or appear. Record the achieved counts after screening. These two groups describe differences in written form. Use their results to choose individual cases to investigate.

## Sources

- **Word forms.** Use the test split of UD Estonian-EDT r2.18 at revision `e0b08dedc5da11339b98768fcd2acc2f7c8cb68e`. Its annotations provide lemmas and morphological features for case and number. The treebank is a separately annotated reference. [Pinned source](https://github.com/UniversalDependencies/UD_Estonian-EDT/tree/e0b08dedc5da11339b98768fcd2acc2f7c8cb68e) · [Annotation and license information](https://universaldependencies.org/treebanks/et_edt/index.html)
- **Articles.** Use the December 1, 2026 Estonian Wikipedia dump and index. Wikimedia lists SHA-1 `e5e1718c2800888d98c9a84e5c00dd6b056a8e85` for the multistream XML and `47214604dff933dd759664781ff4ba318c6a63b7` for its index. Record article IDs, revision IDs, and extracted text hashes in the test manifest. [Snapshot](https://dumps.wikimedia.org/etwiki/20261201/) · [Wikimedia checksums](https://dumps.wikimedia.org/etwiki/20261201/etwiki-20261201-sha1sums.txt) · [Wikimedia licensing and reuse terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content)

The [candidate script](prepare_candidates.py) pins SHA-256 for the source files it reads. Save IDs and annotations needed to locate the tokens and revisions. Fetch the full sources for replay.

### Treebank examples

The Estonian-EDT test split annotates the three example words as common nouns (`NOUN`) in the singular inessive (`Case=Ine`, `Number=Sing`). Each row gives the phrase and the location of the annotated word. [Open the pinned test split as raw text](https://raw.githubusercontent.com/UniversalDependencies/UD_Estonian-EDT/e0b08dedc5da11339b98768fcd2acc2f7c8cb68e/et_edt-ud-test.conllu)

| Surface form | Annotated lemma | Phrase and meaning | Sentence ID | Token | Line |
| --- | --- | --- | --- | ---: | ---: |
| *majas* | *maja* | *meie majas* (“in our house”) | `aja_pm20000218_230` | 13 | 16839 |
| *toas* | *tuba* | *ühes toas* (“in one room”) | `aja_ml200247_1923` | 6 | 10556 |
| *lörtsis* | *lörts* | *põlvini lörtsis* (“knee-deep in slush”) | `aja_pm20000218_136` | 15 | 15328 |

## Build and freeze the test set

1. Start with single alphabetic common nouns whose recorded singular inessive form differs from the lemma and whose lemma matches a Wikipedia title. Normalize Unicode to NFC and apply case folding. Preserve Estonian letters such as *õ*, *ä*, *ö*, and *ü*.
2. Read the source sentence and the article lead to confirm the sense. Use nonredirect articles with searchable opening prose. Exclude disambiguation pages and matches to a different meaning. Record which sentence, token, and article revision establish each eligible case. For *lörtsis* (“in wet snow”), the Estonian Language Institute lists snow on the ground under the same sense as mixed snow-and-rain precipitation. [Dictionary entry for *lörts*](https://sonaveeb.ee/search/unif/dlall/dsall/l%C3%B6rts/1/est)
3. Index the article lead, the opening text before the first section heading. Extract prose and remove templates, references, and file links. Require the title word to occur as a token in that text and the grammatical search form to be absent. This selects cases where exact-word matching misses the target by design.
4. Order eligible pairs in each spelling group by SHA-256 of `etwiki-exp05:<page ID>:<normalized search form>` and choose in that order, keeping article IDs and forms unique across groups. Give each target three queries. Use the exact title, the recorded inessive, and a made-up string. Match the third string to the character edit count of the inessive and preserve the edit operations and positions when generating it. Screen against Estonian reference vocabulary and the target lead. Save the queries before scoring either search method.
5. Add up to two linked articles per target in lead link order, skipping pages already selected. Add 64 background articles in ascending SHA-256 order of `etwiki-exp05:background:<page ID>`. Use the same lead extraction and skip ineligible or duplicate pages. Record the seed, exclusions, and final corpus size. Freeze these inputs and the scorer configuration before the rank comparison.

## Compare and report

- **Surface-form BM25.** Match the original tokens after Unicode NFC normalization and case folding.
- **Lemmatized BM25.** Use Vabamorf from EstNLTK 1.7.5 with `disambiguate=False`, `guess=False`, `propername=False`, and `compound=False`. The search uses a lemma when all readings yield one distinct lemma consisting only of letters. Otherwise it keeps the normalized surface form. Apply the same rule to the query and the indexed text. Record which terms change and why the rule falls back to the surface form. [EstNLTK](https://estnltk.github.io/estnltk)
- **Scoring.** Use BM25 with the same settings as 01 (`k1=1.2`, `b=0.75`) and hold the article collection and extraction fixed. For a tied target, record its last tied position. Report target hits in the first ten and mean reciprocal rank at 10 separately for each query condition. Save the actual term used and the target’s rank for each method. [Existing BM25 scoring code](../01-fiwiki-retrieval/work/run_bm25_smoke_test.py)

Report the rank of the designated article, including individual misses, and scope the findings to this collection. The Finnish and Estonian collections have different articles, queries, and analyzers. Compare search methods within each collection.
