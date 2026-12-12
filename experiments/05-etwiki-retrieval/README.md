# Mini-experiment #5 · Can search find Estonian articles when words change form?

In my test, an exact-word search for *majas* (“in the house”) returned no pages. When the search used the dictionary form *maja* (“house”), the intended article *Maja* ranked first. [Saved *majas* result](results.json#L750-L783)

I compared both methods on the **opening text of 99 Estonian Wikipedia articles**. Each method ran 36 one-word searches, three for each of 12 target articles. I used the exact title, a singular form meaning “in” (the **inessive**) found in Estonian text, and a made-up word. The made-up word took the same number of character edits from the title as the inessive.

For the 12 searches using the grammatical forms, exact-word search missed every target. I chose article openings that lacked those exact forms. **Dictionary-form search put 11 of the 12 targets in the first ten results, including nine in first place.** [Saved results](results.json) · [Design](PROTOCOL.md)

## Why Estonian?

One reason I’m drawn to Estonian is that, like Finnish, it’s a non-Indo-European language spoken in Europe. Both belong to the Finnic branch of the Uralic language family. [The Oxford Guide to the Uralic Languages](https://academic.oup.com/book/43672/chapter-abstract/366303229) · [University of Turku’s overview of Finnic languages](https://users.utu.fi/tekahon/research/projects/finnic-languages/)

I’ve studied Estonian, too, and this project gives me a good excuse to keep learning it. After four studies in Finnish, I wanted to see which search problems would recur with test cases drawn from Estonian text.

### How the words change

In Finnish, *ruoka* (“food”) becomes *ruuassa* (“in the food”). The spelling changes before the ending *-ssa*. The Estonian ending in these examples is *-s*. Add it to *maja* (“house”) and you get *majas* (“in the house”). For *tuba* (“room”), you get *toas* (“in the room”). Removing the *-s* leaves *toa*, so the search still has to connect it to *tuba*. I looked separately at cases that just add *-s* and cases where the spelling changes elsewhere too. [Finnish example](../01-fiwiki-retrieval/README.md#why-start-with-finnish) · [*majas* annotation used in the test](https://github.com/UniversalDependencies/UD_Estonian-EDT/blob/e0b08dedc5da11339b98768fcd2acc2f7c8cb68e/et_edt-ud-test.conllu#L16839) · [*toas* annotation](https://github.com/UniversalDependencies/UD_Estonian-EDT/blob/e0b08dedc5da11339b98768fcd2acc2f7c8cb68e/et_edt-ud-test.conllu#L10556)

Estonian also sometimes has two forms where English would use the same phrase. Both *perre* and *peresse* come from *pere* (“family”) and can mean “into the family.” [Estonian Language Institute’s guide to short forms meaning “into”](https://teatmik.eki.ee/teatmik/luhike-sisseutlev/)

## What I built

I matched noun forms from the Estonian Dependency Treebank to Estonian Wikipedia titles. The first pass found 196 word-form pairs with a title match. A title match can point to the wrong article. For example, the corpus uses *voorus* for a voting round, and the article titled *Voor* describes a glacial hill. I checked that the source sentence and the article opening used the same sense and saved those decisions before scoring. [Candidate preparation](prepare_candidates.py) · [Sense decisions](sense-reviews.json)

I froze six targets whose grammatical form just adds *-s* and six whose spelling changes in other ways. I added 23 linked articles and 64 background articles to give the targets other pages to compete with. I built the made-up search words to match the number, type, and position of the edits in their paired grammatical forms. I screened the strings against the treebank vocabulary and each target’s opening text. [Frozen inputs](fixture.json) · [Test design](PROTOCOL.md#build-and-freeze-the-test-set)

Both runs used the same articles and the same settings for BM25, the method I used to score keyword matches. In the dictionary-form run, I used Vabamorf, an Estonian tool that suggests dictionary forms, on both the queries and the indexed article words. My code used a dictionary form when Vabamorf returned one distinct form made up of letters. Otherwise it kept the original word. [Scoring code](score.py) · [Finnish experiment #1](../01-fiwiki-retrieval/README.md)

## Results

Each search had its own results list and one assigned target article. **Mean reciprocal rank at 10 (MRR@10)** gives 1 for a target in first place, 1/2 for second place, and zero if the target is outside the first ten. I averaged that credit across the searches in each row.

| Search condition | Searches | Target in first ten, exact-word → dictionary-form | MRR@10, exact-word → dictionary-form |
| --- | ---: | ---: | ---: |
| Exact title | 12 | 12 → 12 | 0.896 → 0.903 |
| Estonian form meaning “in” | 12 | 0 → 11 | 0.000 → 0.819 |
| Edit-matched made-up word | 12 | 0 → 0 | 0.000 → 0.000 |

All six searches that just added *-s* put the target first with dictionary-form matching. Five of the six searches with other spelling changes put the target in the first ten. [Results by spelling group](results.json#L90-L206)

The remaining miss was *lörtsis*. The source phrase *põlvini lörtsis* means “knee-deep in slush.” Vabamorf saw *lörtsis* on its own and offered two dictionary forms, *lörts* (“wet snow”) and *lörtsima* (“to spoil”). My rule kept *lörtsis*, which was absent from the target’s opening text, and the article stayed unranked. This is the same kind of failure that motivated query expansion in Finnish experiment #2. [Source phrase](https://github.com/UniversalDependencies/UD_Estonian-EDT/blob/e0b08dedc5da11339b98768fcd2acc2f7c8cb68e/et_edt-ud-test.conllu#L15327-L15328) · [Sense decision](sense-reviews.json#L89-L95) · [Verb entry](https://sonaveeb.ee/search/unif/est/eki/l%C3%B6rtsima/1/est) · [Saved result](results.json#L1322-L1372) · [Finnish query expansion experiment](../02-fiwiki-query-expansion/README.md)

All exact-title searches still found their targets in the first ten. Neither method returned any pages for the 12 made-up words. These findings describe selected forms on a small collection of article leads. The result tracks the rank of the assigned page for each search. A broader relevance study would also judge the other pages in the results. [Per-query results](results.json)

## Reproduce the comparison

Run this from the repository root with Python 3.12. The setup includes the dependencies for the BM25 code I reused from experiment #1. The Wikimedia XML dump is about 339 MB. The build checks the source files, recreates the manifest from the saved sense decisions, and keeps the article text in the temporary directory. The final comparison checks the saved results byte for byte.

```sh
base=experiments/01-fiwiki-retrieval
study=experiments/05-etwiki-retrieval
run_dir=$(mktemp -d)
python3.12 -m venv "$run_dir/.venv"
"$run_dir/.venv/bin/python" -m pip install --only-binary=:all: -r "$study/requirements.txt"
curl -fLSs \
  https://raw.githubusercontent.com/UniversalDependencies/UD_Estonian-EDT/e0b08dedc5da11339b98768fcd2acc2f7c8cb68e/et_edt-ud-test.conllu \
  -o "$run_dir/et_edt-ud-test.conllu"
curl -fLSs \
  https://dumps.wikimedia.org/etwiki/20261201/etwiki-20261201-pages-articles-multistream-index.txt.bz2 \
  -o "$run_dir/etwiki-index.txt.bz2"
curl -fLSs \
  https://dumps.wikimedia.org/etwiki/20261201/etwiki-20261201-pages-articles-multistream.xml.bz2 \
  -o "$run_dir/etwiki.xml.bz2"
PYTHONPATH="$base/work" "$run_dir/.venv/bin/python" -B "$study/build_inputs.py" \
  "$run_dir/et_edt-ud-test.conllu" "$run_dir/etwiki-index.txt.bz2" \
  "$run_dir/etwiki.xml.bz2" "$run_dir/fixture.json" \
  --reviews "$study/sense-reviews.json" --corpus "$run_dir/corpus.jsonl"
cmp "$study/fixture.json" "$run_dir/fixture.json"
MPLCONFIGDIR="$run_dir/mplconfig" PYTHONPATH="$base/work:$base/retrieval" \
  "$run_dir/.venv/bin/python" -B "$study/score.py" \
  "$run_dir/fixture.json" "$run_dir/corpus.jsonl" "$run_dir/results.json"
cmp "$study/results.json" "$run_dir/results.json"
```

I verified the replay on macOS with Apple silicon and Python 3.12.3. [Sources and scoring rules](PROTOCOL.md)

## Estonian follow-ups

- **#6 · Query expansion for ambiguous Estonian searches.** I kept this index fixed and let the search try the typed form and Vabamorf’s candidate dictionary forms. *Lörts* moved to first place. I also checked the relevance of the added results for three fresh searches. [Estonian query expansion experiment](../06-etwiki-query-expansion/README.md)
- **#7 · Search with short and long Estonian word forms.** I’ll compare pairs such as *perre* and *peresse*, which can both mean “into the family.” Each pair will use the same target article and a source sentence for each form. I’ll check whether the analyzer maps both to the same dictionary form and whether the two searches rank the target differently. [Estonian Language Institute’s guide](https://teatmik.eki.ee/teatmik/luhike-sisseutlev/)
- **#8 · How tokenizers split Finnish and Estonian words.** I’ll build pairs of dictionary and inflected forms from sources in each language. I’ll put the pairs through the same tokenizers and compare how token counts and splits change when the words take forms that express a similar grammatical relationship. [July Estonian research notes](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/46058ba391916628460e5c62aa2232191b4612ac/docs/languages/estonian.md#future-experiments)
- **#9 · English and Russian influence on Estonian search.** I’ll compare three ways to phrase the same search in Estonian. I’ll start with a reference wording and use matched variants based on documented examples of English and Russian influence. The first test will focus on one kind of change, such as wording borrowed through translation, and track the rank of the same intended page. [Earlier notes on language contact](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/184f0d6857cc8cd96b5b943e2e5dff7aff99db66/docs/comparative-methodology.md#language-contact)

I also want to return to analyzer disagreements, especially for compounds. My summer notes have two other questions for later. Can an Estonian query find a relevant article written in Finnish or Russian? Do multilingual embeddings reflect shared ancestry and historical borrowing in different ways? [Archived Estonian language profile](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/46058ba391916628460e5c62aa2232191b4612ac/docs/languages/estonian.md#future-experiments)
