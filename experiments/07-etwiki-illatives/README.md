<a name="mini-experiment-7--do-short-and-long-estonian-forms-find-the-same-article"></a>
<a name="mini-experiment-07--do-short-and-long-estonian-forms-find-the-same-article"></a>

# Mini-experiment 07 · Regression checks for paired Estonian query forms

Two Estonian queries can express the same intent and behave differently in search. With exact token matching, *tasku* found the article about a pocket at rank one, while *taskusse* returned zero results. Both forms can mean “into the pocket.” After lemmatization, both queries used *tasku*, the **lemma** (dictionary headword), and put the intended article first. [Saved analyzer readings and ranks](results.json#L291-L398)

I built a paired regression fixture around five examples like this on 103 Estonian Wikipedia article openings. It checks both the term passed to the ranker and the intended article’s rank. **Lemmatization produced the same term and the same top-ten target rank for both forms in all five pairs.** Four targets ranked first and one ranked second. [Paired results](results.json#L32-L89)

## How I tested it

Estonian has short and long forms of the **illative**, a grammatical case that can express direction into something. For each search configuration, I held the intended noun sense, target article, and index fixed across the two queries in a pair. The comparison changes the one-word query form. The two search configurations differ in how they normalize text at indexing and query time. [Estonian Language Institute’s guide](https://teatmik.eki.ee/teatmik/luhike-sisseutlev/) · [Protocol](PROTOCOL.md)

I screened the pinned Estonian Dependency Treebank train and test splits for singular common nouns attested in both forms. I used the treebank’s additive tag (`Case=Add`) for the short form and its illative tag (`Case=Ill`) plus the ending *-sse* for the long form. Six pairs qualified for a sense check against matching nonredirect article titles. I kept four after comparing both source sentences with the article opening. For example, the *fookusse/fookusesse* sentences use “focus” to mean attention, while the matching article describes focus in optics. [Treebank case tags](https://universaldependencies.org/et/feat/Case.html) · [Selection code](build_pairs.py) · [Sense decisions](sense-reviews.json)

I added *perre/peresse* as a separate example from the Estonian Language Institute’s grammar guide. It gives both forms in the same example about bringing a dog into a family. The snapshot redirects *Pere* to *Perekond*, so I used *Perekond* as the intended article for both searches. I started with the 99 article openings from 05, added four target openings, and froze all five pairs before scoring. [Experiment 05](../05-etwiki-retrieval/README.md) · [Frozen pairs and source records](fixture.json) · [Protocol](PROTOCOL.md)

Both methods used the same article openings and settings for BM25, a keyword ranking function. Both used Unicode normalization (NFC) and case folding for case-insensitive matching.

- **Surface-form BM25** matched the typed form to the same word form in the article openings after that preprocessing.
- **Lemmatized BM25** used the Vabamorf morphological analyzer on the query and indexed text. The search adapter used a lemma when the analyses yielded exactly one distinct alphabetic lemma. Otherwise it kept the case-folded surface form. [Scoring code](score_pairs.py) · [Analyzer settings](../05-etwiki-retrieval/PROTOCOL.md#compare-and-report)

## Target ranks

Each rank pair is in short-form, long-form order. **Unranked** means the intended article received no positive score. The scorer records the last position in a tie.

| Short / long search | Intended article | Surface-form BM25 ranks | Lemmatized BM25 ranks and term | Meaning in the source examples |
| --- | --- | --- | --- | --- |
| *koju* / *kodusse* | *Kodu* | Unranked / unranked | 1 / 1 (*kodu*) | to someone’s home |
| *muuseumi* / *muuseumisse* | *Muuseum* | Unranked / unranked | 1 / 1 (*muuseum*) | into a museum |
| *tasku* / *taskusse* | *Tasku* | 1 / unranked | 1 / 1 (*tasku*) | into the pocket |
| *tootmisse* / *tootmisesse* | *Tootmine* | Unranked / unranked | 1 / 1 (*tootmine*) | into production |
| *perre* / *peresse* (guide example) | *Perekond* | Unranked / unranked | 2 / 2 (*pere*) | into the family |

The surface-form baseline produced four pairs in which both targets were unranked and one short-only hit. It returned no results for nine of the ten individual queries. Lemmatized BM25 found all five targets in the top ten for each form. Mean reciprocal rank at ten (MRR@10) rose from 0.20 for the short forms and 0.00 for the long forms to 0.90 for each. The measure gives each query credit equal to one divided by its target rank, or zero if the target is outside the top ten. [Summary results](results.json#L32-L89)

In the pocket example, the short illative *tasku* is spelled like the lemma and appears in the article opening. Vabamorf returned three analyses for *tasku* (short illative, genitive, and nominative). All three agreed on the lemma. The adapter searched for that lemma for both *tasku* and *taskusse*. This is why the normalization check compares distinct lemmas as well as recording individual analyses. [Saved *Tasku* analyzer readings and ranks](results.json#L291-L398)

The family pair exposes a different issue. Both *perre* and *peresse* resolved to *pere*. In a separate replay of the same lemmatized index, I sorted the scores from `term_scores("pere")`. The detached-house article *Eramu* ranked first at 4.383. Its opening uses *pere* once in 48 indexed tokens to describe a house for one family. The intended family article, *Perekond*, scored 3.288 with two occurrences in 226 indexed tokens. BM25’s length adjustment outweighed the extra occurrence in *Perekond*. Since both variants already sent the same correct lemma, I’d start any investigation of that ordering with the index and ranking. [Saved *Perekond* analyzer readings and ranks](results.json#L491-L582) · [Term scorer](../01-fiwiki-retrieval/work/run_bm25_smoke_test.py#L57-L68) · [Pinned *Eramu* article](https://et.wikipedia.org/w/index.php?oldid=6741309)

## What the results cover

This fixture measures the rank of one assigned page for each of ten one-word queries. Four pairs come from sense-checked treebank examples and one comes from a grammar guide. The surface-form and lemmatized methods each use their own index over the same article text, so the comparison covers the combined effect of normalization at indexing and query time. To extend the release evidence, I’d sample representative multiword queries and have Estonian-speaking reviewers judge the returned pages. [Frozen pairs and source records](fixture.json)

The Webis query-variation benchmark tests how retrieval models respond to query changes such as typos and paraphrases. GliLem compares Estonian preprocessing methods with BM25 on a translated entity-search benchmark. Study 07 complements those approaches with a narrower diagnostic. It ties one attested Estonian form contrast to the analyzer’s readings, the term the search adapter emits, and the rank of a known target. [Webis GitHub repository](https://github.com/webis-de/EMNLP-24) · [Webis paper](https://aclanthology.org/2024.findings-emnlp.248/) · [GliLem paper](https://aclanthology.org/2025.nodalida-1.10/)

## How I’d use the pairs in a regression check

For an Estonian help center or catalog, I’d run both forms of known equivalent queries before and after an analyzer or index update. I’d compare the emitted search term and keep a target-rank expectation for each query. [Scoring code](score_pairs.py)

- **Different emitted terms.** Inspect the saved analyses and adapter’s fallback rule to find where the forms diverged. Add fallback cases such as *lörtsis* to cover queries for which the analyzer proposes distinct lemmas. [Earlier query fallback](../06-etwiki-query-expansion/README.md#how-i-tested-it)
- **Same term, lower ranks.** Inspect the index and scoring. A paired-rank check alone would pass if both targets fell from first to third together. Separate expectations for the two ranks catch a drop in both. [Paired target ranks](results.json#L32-L89)

## Reproduce the comparison

Run this block from the repository root with Python 3.12, Bash, and `curl`. The [shared setup](../05-etwiki-retrieval/prepare_replay.sh) rebuilds the earlier corpus from the pinned Wikipedia dump, about 339 MB, and the treebank test split. The next steps add the train split, rebuild the paired fixture and corpus, and compare the results byte for byte. Each `cmp` is silent when the files match.

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  prior=experiments/05-etwiki-retrieval
  study=experiments/07-etwiki-illatives
  run_dir=$(mktemp -d)
  bash "$prior/prepare_replay.sh" "$run_dir"
  curl -fLSs --retry 3 \
    https://raw.githubusercontent.com/UniversalDependencies/UD_Estonian-EDT/e0b08dedc5da11339b98768fcd2acc2f7c8cb68e/et_edt-ud-train.conllu \
    -o "$run_dir/et_edt-ud-train.conllu"
  python="$run_dir/.venv/bin/python"
  export MPLCONFIGDIR="$run_dir/mplconfig" PYTHONPATH="$base/work:$base/retrieval:$prior"

  "$python" -B "$study/build_pairs.py" \
    "$run_dir/et_edt-ud-train.conllu" "$run_dir/et_edt-ud-test.conllu" \
    "$run_dir/etwiki-index.txt.bz2" "$run_dir/etwiki.xml.bz2" \
    "$run_dir/fixture.json" "$run_dir/corpus.jsonl" "$run_dir/exp07-fixture.json" \
    --reviews "$study/sense-reviews.json" --corpus "$run_dir/exp07-corpus.jsonl"
  cmp "$study/fixture.json" "$run_dir/exp07-fixture.json"

  "$python" -B "$study/score_pairs.py" \
    "$run_dir/exp07-fixture.json" "$run_dir/exp07-corpus.jsonl" "$run_dir/exp07-results.json"
  cmp "$study/results.json" "$run_dir/exp07-results.json"
  printf 'Verified results in %s\n' "$run_dir"
)
```

I verified the replay on Apple silicon macOS with Python 3.12.3, cached source files, and a provisioned environment.

## Next steps

Experiment 08 compares how tokenizers split lemmas and their paired inflected forms in Finnish and Estonian. It records how each tokenizer segments the written form. [Comparative tokenization study](../08-fi-et-tokenization/README.md)
