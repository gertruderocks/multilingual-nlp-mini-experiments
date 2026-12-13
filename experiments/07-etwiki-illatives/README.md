<a name="mini-experiment-7--do-short-and-long-estonian-forms-find-the-same-article"></a>

# Mini-experiment 07 · Do short and long Estonian forms find the same article?

A reader can type *perre* or *peresse* to express the same idea, “into the family.” I wanted to know whether Estonian search would return the same intended article for both forms. I tested five pairs on the opening text of 103 Estonian Wikipedia articles. Matching the surface forms found the intended article for one of the ten queries. **Lemmatization mapped both forms to the same lemma (dictionary headword) in all five pairs.** Each intended article reached the same top-ten rank for both forms. [Estonian Language Institute’s guide](https://teatmik.eki.ee/teatmik/luhike-sisseutlev/) · [Paired results](results.json#L32-L89)

## How I tested it

Estonian has short and long forms of the **illative**, a grammatical case that can express direction into something. The earlier query expansion experiment showed what happens when a single typed word has multiple candidate lemmas. Here I held the intended noun sense and article fixed and changed the inflected query form. [Earlier query expansion experiment](../06-etwiki-query-expansion/README.md)

I screened the pinned Estonian Dependency Treebank train and test splits for singular common nouns attested in both forms. I used the treebank's additive tag (`Case=Add`) for the short form and its illative tag (`Case=Ill`) plus the ending *-sse* for the long form. Six pairs had a matching nonredirect article title. I kept four after reading the two source sentences and the article opening for the same noun sense. For example, the *fookusse/fookusesse* sentences use “focus” to mean attention, while the matching article describes focus in optics. [Treebank case tags](https://universaldependencies.org/et/feat/Case.html) · [Selection code](build_pairs.py) · [Sense decisions](sense-reviews.json)

I added *perre/peresse* as a separate example from the Estonian Language Institute’s grammar guide. It gives both forms in the same example about bringing a dog into a family. The snapshot redirects *Pere* to *Perekond*, so I used *Perekond* as the intended article for both searches. I started with the 99 article openings from 05, added four target openings, and froze all five pairs before scoring. [Experiment 05](../05-etwiki-retrieval/README.md) · [Frozen pairs and source records](fixture.json) · [Protocol](PROTOCOL.md)

Both methods used the same article openings and settings for BM25, a keyword ranking function. Both used Unicode normalization (NFC) and case folding for case-insensitive matching.

- **Surface-form BM25** matched the typed form to the same word form in the article openings after that preprocessing.
- **Lemmatized BM25** used the Vabamorf morphological analyzer on the query and indexed text. The search adapter used a lemma when the analyses yielded exactly one distinct alphabetic lemma. Otherwise it kept the case-folded surface form. [Scoring code](score_pairs.py) · [Analyzer settings](../05-etwiki-retrieval/PROTOCOL.md#compare-and-report)

## Target ranks

Each rank pair is in short-form, long-form order. **Unranked** means the intended article received no positive score.

| Short / long search | Intended article | Surface-form BM25 ranks | Lemmatized BM25 ranks and term |
| --- | --- | --- | --- |
| *koju* / *kodusse* | *Kodu* | Unranked / unranked | 1 / 1 (*kodu*) |
| *muuseumi* / *muuseumisse* | *Muuseum* | Unranked / unranked | 1 / 1 (*muuseum*) |
| *tasku* / *taskusse* | *Tasku* | 1 / unranked | 1 / 1 (*tasku*) |
| *tootmisse* / *tootmisesse* | *Tootmine* | Unranked / unranked | 1 / 1 (*tootmine*) |
| *perre* / *peresse* (guide example) | *Perekond* | Unranked / unranked | 2 / 2 (*pere*) |

The short illative *tasku* is spelled like the lemma and appears in the article opening. That let surface-form BM25 find the target for the short form. Vabamorf returned three morphological analyses for *tasku* (short illative, genitive, and nominative). They all shared the lemma *tasku*, so the search adapter used it for both queries and *taskusse* reached the same article. [Saved *Tasku* analyzer readings and ranks](results.json#L291-L398)

The result to check is which term reaches the ranker. Once both forms use the same term on a fixed index, BM25 gives them the same ranks. The two family queries used *pere* and reached *Perekond* at rank two. Tracking the target’s absolute rank alongside pair agreement would surface a drop that affects both forms together. [Saved *Perekond* analyzer readings and ranks](results.json#L491-L582)

## What the results cover

This pilot measures the rank of one intended page for each of ten one-word queries. Four pairs come from sense-checked treebank examples and one comes from a grammar guide. A wider test would include more representative queries and check relevance across the returned pages. [Frozen pairs and source records](fixture.json)

## How I’d use the pairs in a regression check

I’d run both forms in each pair before and after an update to the Estonian analyzer. I’d compare the term sent to the ranker and the intended article’s rank. If the pair starts producing different terms, I’d inspect the saved morphological analyses and the adapter's term selection to see where the two forms diverged. If both still use the same term and the target drops for both, I’d investigate index or ranking changes. I’d extend the test with forms that can trigger surface-form fallback, as *lörtsis* did in an earlier study. [Scoring code](score_pairs.py) · [Earlier query fallback](../06-etwiki-query-expansion/README.md#how-i-tested-it)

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
