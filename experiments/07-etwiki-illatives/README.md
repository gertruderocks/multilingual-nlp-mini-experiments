# Mini-experiment #7 · Do short and long Estonian forms find the same article?

A search for *perre* or *peresse* can express the same idea, “into the family.” I compared five such pairs on the opening text of 103 Estonian Wikipedia articles. Exact-word search found the intended article for one of the ten queries. **Dictionary-form search mapped both words in every pair to the same term and gave the intended article the same rank.** All five articles reached the top ten. [Estonian Language Institute’s guide](https://teatmik.eki.ee/teatmik/luhike-sisseutlev/) · [Saved results](results.json)

## How I tested it

Estonian has short and long forms of the **illative**, a grammatical case that can express direction into something. The earlier query expansion experiment showed what happens when a single typed word has multiple candidate dictionary forms. Here I held the intended meaning and article fixed and changed the grammatical form the reader typed. [Earlier query expansion experiment](../06-etwiki-query-expansion/README.md)

I screened the pinned Estonian Dependency Treebank train and test splits for singular common nouns attested in both forms. Six pairs had a matching nonredirect article title. I kept four after reading the two source sentences and the article opening for the same noun sense. For example, the *fookusse/fookusesse* sentences use “focus” to mean attention, while the matching article describes focus in optics. [Selection code](build_pairs.py) · [Sense decisions](sense-reviews.json)

I added *perre/peresse* as a separate example from the Estonian Language Institute’s grammar guide. It gives both forms in the same example about bringing a dog into a family. The snapshot redirects *Pere* to *Perekond*, so I used *Perekond* as the intended article for both searches. I started with the 99 article openings from #5, added four target openings, and froze all five pairs before scoring. [Experiment #5](../05-etwiki-retrieval/README.md) · [Frozen pairs and source records](fixture.json) · [Protocol](PROTOCOL.md)

Both methods used the same article openings, ignored letter case, and used the same settings for BM25, a keyword scoring method.

- **Exact-word search** matched the typed form to the words in the openings.
- **Dictionary-form search** used Vabamorf, an Estonian word-form analyzer, on the queries and the indexed words. The code used a dictionary form when the analyzer returned one distinct form made up of letters. Otherwise it kept the typed form. [Scoring code](score_pairs.py) · [Analyzer settings](../05-etwiki-retrieval/PROTOCOL.md#compare-and-report)

## Target ranks

Ranks are shown in short-form, long-form order. **Unranked** means the intended article received no positive score.

| Short / long search | Intended article | Exact-word ranks | Dictionary term | Dictionary-form ranks |
| --- | --- | --- | --- | --- |
| *koju* / *kodusse* | *Kodu* | Unranked / unranked | *kodu* | 1 / 1 |
| *muuseumi* / *muuseumisse* | *Muuseum* | Unranked / unranked | *muuseum* | 1 / 1 |
| *tasku* / *taskusse* | *Tasku* | 1 / unranked | *tasku* | 1 / 1 |
| *tootmisse* / *tootmisesse* | *Tootmine* | Unranked / unranked | *tootmine* | 1 / 1 |
| *perre* / *peresse* (guide example) | *Perekond* | Unranked / unranked | *pere* | 2 / 2 |

The short illative *tasku* is spelled like the dictionary form and appears in the article opening. That let exact-word search find the target for the short form. Vabamorf gave *tasku* three case readings, all with the same dictionary form. The dictionary-form search used *tasku* for both queries, so *taskusse* reached the same article. [Saved *Tasku* analyzer readings and ranks](results.json)

The result to check is which term the analyzer supplies. Once both forms use the same term on a fixed index, BM25 gives them the same ranks. In the family example, both queries used *pere* and reached *Perekond* at rank two. Equal ranks can still leave another page ahead of the intended article. [Analyzer readings and target ranks](results.json)

## What the results cover

This is a pilot on four sense-checked treebank pairs and one example from a grammar guide. It measures the rank of one intended page for each of ten one-word queries. The pairs show what the dictionary-form rule did in these cases. A wider sample could include short forms that cause the analyzer to keep the typed word, as happened with *lörtsis* in the earlier study. [Earlier analyzer fallback](../06-etwiki-query-expansion/README.md#how-i-tested-it)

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

The next study will look at how tokenizers split paired dictionary and inflected forms in Finnish and Estonian. Where this experiment used a dictionary form to connect the short and long searches, the next one will measure what a tokenizer does with each written form. [Estonian follow-ups](../05-etwiki-retrieval/README.md#estonian-follow-ups)
