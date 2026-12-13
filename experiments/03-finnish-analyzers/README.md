<a name="mini-experiment-3--comparing-two-finnish-word-analyzers"></a>

# Mini-experiment 03 · Comparing two Finnish word analyzers

When a Finnish search misses a compound word, the query filter is one place to check. I traced dictionary forms from two Finnish word analyzers, PyVoikko and PyOmorfi, through the filters that choose which forms to pass to search. The expected form came from the annotation for each word in its original sentence. [Test words](fresh-queries.json) · [Comparison code](compare.py)

On 13 of the 60 test words, PyVoikko returned the expected form and the filter discarded it because the entry also listed the parts of a compound. A check of the saved output found that keeping the full form would have let the filter pass the expected PyVoikko form for **57 of 60 words**, up from **40 of 60**. That gives a search team a specific rule to test before changing how it handles compounds. [Saved results](results.json) · [Compound audit](#what-the-compound-audit-found)

## One word, two outputs

I gave both tools *koulupäivän* from *rankan koulupäivän jälkeen* (“after a tough school day”). Its dictionary form is *koulupäivä* (“school day”), a compound of *koulu* (“school”) and *päivä* (“day”). [Test-case annotation](fresh-queries.json#L54-L60)

The query rule keeps the original word and adds eligible dictionary forms. I set the filters for each analyzer before the run. For a compound, I wanted the search to try the full form *koulupäivä* without adding *koulu* and *päivä* as separate search terms. [Earlier query expansion experiment](../02-fiwiki-query-expansion/README.md)

- **PyVoikko** returned one entry with *koulupäivä* in the whole-word field (`BASEFORM`) and *koulu* and *päivä* in a separate parts field (`COMPOUND_PARTS`). I set the filter to skip the entire entry when the parts field was filled, so it discarded the full form too. Since the fields are separate, the code could have kept *koulupäivä* and ignored the parts.
- **PyOmorfi** returned two entries. One listed *koulu* and *päivä*. The other listed *koulupäivä* on its own, so the filter kept it.

![Both tools return koulupäivä. PyVoikko gives it alongside the compound’s parts, so the filter skips that entry. PyOmorfi also gives it in a separate entry, so the filter keeps it.](koulupaivan-analyzer-outputs.svg)

[Recorded outputs for this word](results.json#L423-L475) · [Filter rules set before the comparison](PROTOCOL.md#analyzer-inputs-and-candidate-sets)

## Why it matters for search

Suppose someone types *koulupäivän* into a Finnish help center and the article they need uses *koulupäivä*. The search needs a way to connect those two forms. Before tuning the ranker, I’d inspect which dictionary forms the analyzer returned and which ones reached the query. Here the expected form was present in the analyzer output and absent from the final candidate set.

The same trace gives a team a starting point when search supplies the source material for an AI answer, as in retrieval-augmented generation (RAG). [How RAG uses search](https://learn.microsoft.com/en-us/azure/foundry/concepts/retrieval-augmented-generation)

[Experiment 01](../01-fiwiki-retrieval/README.md) compared exact-word search with dictionary-form matching. Experiment 02 kept the article index fixed and changed which terms the search could try. This experiment looks at the preceding step in the pipeline, where the search code picks which dictionary forms to use.

## Voikko and Omorfi

| Project | What it does |
| --- | --- |
| Voikko | Finnish language software that grew out of spell-checking. It analyzes word forms and supports spelling, grammar checking, and hyphenation. [Voikko project](https://voikko.puimula.org/) |
| Omorfi | An open Finnish lexicon and set of language tools. It can work back from an inflected word such as *koulupäivän* to its dictionary form or generate inflected forms from a dictionary entry. [Omorfi project](https://flammie.github.io/omorfi/) |

I tested the Python packages PyVoikko 0.6 and PyOmorfi 1.0.1 and pinned the checksums of their bundled models. [PyVoikko](https://pypi.org/project/pyvoikko/0.6/) · [PyOmorfi](https://pypi.org/project/pyomorfi/1.0.1/)

## How I tested it

I chose 60 inflected forms of singular common nouns from the Finnish-FTB test set, a collection of annotated Finnish sentences. The sample had 15 words in each of four grammatical cases. I gave both tools each word on its own and checked whether their accepted forms included the dictionary form annotated in the source sentence. Other candidates can be valid readings of the word in isolation. The test ends at query-term selection. I report the eight search words from experiment 01’s misses separately from the 60-word comparison.

Capitalization can change what the tools return, so I tried each word as written and in lowercase when that changed it. For one of the eight earlier searches, I tried *Unionissa* (“in the union”) and its lowercase form *unionissa*. The code kept eligible suggestions made up of letters and counted different capitalizations of the same form as one suggestion. A word could still have several distinct suggestions if they came from separate entries that passed the rule. I saved the entries the filter considered, including the ones it skipped. [Selection code](select_queries.py) · [Exact rules by analyzer](PROTOCOL.md#how-the-saved-run-applied-the-rules)

## Results

| Where the expected form passed the rule | Words out of 60 |
| --- | ---: |
| Both | 40 |
| PyVoikko only | 0 |
| PyOmorfi only | 13 |
| Neither | 7 |

For 34 words, the filter kept the same form or forms from both tools. For six more, their sets of accepted forms partly overlapped. The expected form passed for 40 words with PyVoikko and 53 with PyOmorfi. These counts reflect the two Python packages under the stated rules. [Results by word and grammatical case](results.json)

### What the compound audit found

After the run, I used the saved output to check a simpler rule for PyVoikko. Keep the full form from `BASEFORM` when it is made up of letters, including when the entry lists parts in a separate field. Leave the parts out.

That rule would keep the expected form for **57 of 60 words**, up from **40 of 60**. It would recover the expected form in all 13 cases where only PyOmorfi’s form passed, and in four cases where neither passed. The audit counts which expected forms the revised filter would pass on the saved output. Article ranks and result relevance need a separate test. [Compound audit](results.json#L178-L185)

<a name="an-earlier-ranking-example-from-experiment-2"></a>

### An earlier ranking example from experiment 02

For *Unionissa*, both tools offered *unioni*. PyOmorfi also offered *Union* as a name. In experiment 02, the search used that extra form as lowercase *union*. It matched the English name of the International Union of Pure and Applied Chemistry, whose page ranked first. The intended article, *Unioni*, came second. [Saved ranking from experiment 02](../02-fiwiki-query-expansion/results.json#L5581-L5624) · [Analyzer outputs for Unionissa](results.json#L3623-L3694)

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

Experiment 04 compares Finnish tokenization and tests dense retrieval against the original BM25 runs. In 05, I used the Estonian analyzer Vabamorf for a dictionary-form search on Estonian Wikipedia. [Experiment 04](../04-fiwiki-tokenization-dense/README.md) · [Experiment 05](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)
