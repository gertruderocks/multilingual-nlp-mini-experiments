<a name="mini-experiment-3--comparing-two-finnish-word-analyzers"></a>
<a name="mini-experiment-03--comparing-two-finnish-word-analyzers"></a>

# Mini-experiment 03 · Comparing two Finnish morphological analyzers

PyVoikko and PyOmorfi both found the **lemma**, or dictionary headword, *koulupäivä* (“school day”) for the input *koulupäivän*. These **morphological analyzers** propose lemmas and grammatical features for a word. My search filter kept *koulupäivä* from PyOmorfi and dropped it from PyVoikko because that analysis also listed the parts of the **compound**, *koulu* (“school”) and *päivä* (“day”). I checked each result against the reference lemma annotated in the original sentence. [Test words](fresh-queries.json) · [Comparison code](compare.py) · [Universal Dependencies morphology](https://universaldependencies.org/u/overview/morphology.html)

In a post-run audit of the saved output, I found **17 of 60 words** whose reference lemma the PyVoikko filter dropped for this reason. Keeping the whole-word lemma would raise the number of words that passed the filter with their reference lemma from **40 to 57 of 60**. The audit identifies a filter change to test in a separate search ranking experiment. [Saved results](results.json) · [Compound audit](#what-the-compound-audit-found)

## One word, two outputs

I gave both tools *koulupäivän* from *rankan koulupäivän jälkeen* (“after a tough school day”). It’s an **inflected form**, a grammatical form of *koulupäivä*, used here with *jälkeen* (“after”). [Test-case annotation](fresh-queries.json#L54-L60)

In the earlier **query expansion** study, search kept the word as typed, with capitalization normalized, and added eligible candidate lemmas. Here I compared which lemmas would reach that kind of query. For a compound, I wanted the filter to pass the whole word *koulupäivä* and leave out *koulu* and *päivä* as separate search terms. I set both analyzers’ filters before the run. [Earlier query expansion experiment](../02-fiwiki-query-expansion/README.md)

- **PyVoikko** returned one analysis with *koulupäivä* in the whole-word field (`BASEFORM`) and *koulu* and *päivä* in a separate components field (`COMPOUND_PARTS`). I set the filter to skip the entire analysis when the components field was filled, so it discarded the whole-word lemma too. Since the fields are separate, the code could have kept *koulupäivä* and left out the components.
- **PyOmorfi** returned two analyses. One listed the compound components *koulu* and *päivä*. The other listed the single lemma *koulupäivä*, which passed the filter.

![Both tools return koulupäivä. PyVoikko gives it alongside the compound’s parts, so the filter skips that entry. PyOmorfi also gives it in a separate entry, so the filter keeps it.](koulupaivan-analyzer-outputs.svg)

[Recorded outputs for this word](results.json#L423-L475) · [Filter rules set before the comparison](PROTOCOL.md#analyzer-inputs-and-candidate-sets)

## Why it matters for search

Suppose someone types *koulupäivän* into a Finnish help center and the article they need uses *koulupäivä*. The search needs a way to connect those two forms. Before tuning the ranker, I’d inspect which candidate lemmas the analyzer returned and which ones reached the query. Here the reference lemma appeared in the analyzer output and the filter removed it.

The same trace gives a team a starting point when search supplies the source material for an AI answer, as in retrieval-augmented generation (RAG). [How RAG uses search](https://learn.microsoft.com/en-us/azure/foundry/concepts/retrieval-augmented-generation)

[Experiment 01](../01-fiwiki-retrieval/README.md) compared keyword ranking using written word forms with ranking using eligible lemmas. Experiment 02 tested adding candidate lemmas to the query. This experiment looks at the preceding step, where the search code selects which lemmas to use.

## Voikko and Omorfi

| Project | What it does |
| --- | --- |
| Voikko | Finnish language software that grew out of spell-checking. It analyzes word forms and supports spelling, grammar checking, and hyphenation. [Voikko project](https://voikko.puimula.org/) |
| Omorfi | Open Finnish morphological resources and tools for analyzing word forms and generating inflections. [Omorfi project](https://github.com/flammie/omorfi) |

I tested the Python packages PyVoikko 0.6 and PyOmorfi 1.0.1 and pinned the checksums of their bundled models. [PyVoikko](https://pypi.org/project/pyvoikko/0.6/) · [PyOmorfi](https://pypi.org/project/pyomorfi/1.0.1/)

## How I tested it

I chose 60 inflected forms of singular common nouns from Finnish-FTB, a collection of annotated Finnish sentences. The sample had 15 words in each of four **grammatical cases**, forms that mark relationships such as location. I gave both tools each word on its own and checked whether the accepted candidates included the lemma assigned in the source sentence. Other candidates can be valid readings, or interpretations, of an isolated word. I report the eight search words from experiment 01’s misses separately from the 60-word comparison.

Capitalization can change the analyzer output. I tried the spelling recorded in the source and the form after Unicode **case folding**, which standardizes capitalization for matching. One example is *Unionissa* alongside *unionissa* (“in the union”). The filters kept eligible whole-word candidates made up of letters, then normalized them and removed duplicates. Separate analyses could still supply several distinct lemmas. I saved the readings passed into the whole-word filters, including readings those filters excluded. [Selection code](select_queries.py) · [Exact rules by analyzer](PROTOCOL.md#how-the-saved-run-applied-the-rules)

## Results

| Where the reference lemma passed the filter | Words out of 60 |
| --- | ---: |
| Both | 40 |
| PyVoikko only | 0 |
| PyOmorfi only | 13 |
| Neither | 7 |

For 34 words, both tools produced identical nonempty candidate sets after filtering. For six more, the sets partly overlapped. The reference lemma passed for 40 words with PyVoikko and 53 with PyOmorfi. These counts reflect the two Python packages under the stated rules. [Results by word and grammatical case](results.json)

### What the compound audit found

After the run, I used the saved output to check a simpler rule for PyVoikko. Keep the alphabetic whole-word lemma from `BASEFORM` even when the analysis lists components in a separate field. Leave the components out.

That rule would keep the reference lemma for **57 of 60 words**, up from **40 of 60**. It would recover the reference lemma in all 13 cases where only PyOmorfi’s candidate passed, and in four cases where neither analyzer’s candidate passed. The audit counts which reference lemmas the revised filter would pass on the saved output. Article ranks and result relevance need a separate test. [Compound audit](results.json#L178-L185)

<a name="an-earlier-ranking-example-from-experiment-2"></a>

### An earlier ranking example from experiment 02

For *Unionissa*, both tools offered *unioni*. PyOmorfi also offered *Union* as a name. In experiment 02, the search used that extra form as lowercase *union*. It matched the English name of the International Union of Pure and Applied Chemistry, whose page ranked first. The assigned article, *Unioni*, came second. [Saved ranking from experiment 02](../02-fiwiki-query-expansion/results.json#L5581-L5624) · [Analyzer outputs for Unionissa](results.json#L3623-L3694)

## Open question about compounds

Before changing the filter, I’d add *koulupäivän* as a regression case. I’d check that the code keeps *koulupäivä* and leaves out *koulu* and *päivä* when they appear only as parts. Then I’d compare the current and proposed filters on new Finnish compound searches with the analyzer, article index, and ranker fixed. I’d track the intended pages’ ranks, review added results for relevance, and include searches that already find the right page.

## Reproduce the comparison

Set up the pinned Python environment from experiment 01 and run from the repository root. The replay uses the committed test words and earlier results, so it can run without the Wikipedia dump. [Python environment setup](../01-fiwiki-retrieval/REPRODUCE.md#1-set-up-the-environment)

```sh
base=experiments/01-fiwiki-retrieval
study=experiments/03-finnish-analyzers
run_dir=$(mktemp -d)
PYTHONPATH="$base/work" "$base/.venv/bin/python" -B "$study/compare.py" \
  --output "$run_dir/results.json"
cmp "$study/results.json" "$run_dir/results.json"
```

To regenerate the test words, place the pinned `fi_ftb-ud-test.conllu` at `$base/downloads/reference-ftb/fi_ftb-ud-test.conllu` and run the selector using the shell variables from the previous block. It verifies the source checksum and runs without either analyzer. [Download the pinned Finnish-FTB test file](https://raw.githubusercontent.com/UniversalDependencies/UD_Finnish-FTB/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu)

```sh
python3.12 "$study/select_queries.py" --output "$run_dir/fresh-queries.json"
cmp "$study/fresh-queries.json" "$run_dir/fresh-queries.json"
```

## Next experiments

Experiment 04 compares how models split Finnish words into tokens and tests embedding-based search against the original keyword runs. In 05, I used the Estonian morphological analyzer Vabamorf to select lemmas for keyword search on Estonian Wikipedia. [Experiment 04](../04-fiwiki-tokenization-dense/README.md) · [Experiment 05](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)
