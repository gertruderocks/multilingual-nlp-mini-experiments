# Mini-experiment #3 · Comparing two Finnish word analyzers

I tested how my code handles dictionary forms suggested by two **Finnish word analyzers**, PyVoikko and PyOmorfi. I gave both tools the same 60 words, one at a time, and recorded which forms my code kept as possible search terms. The test stopped before retrieving or ranking any articles.

**How often did my code keep the dictionary form that fit the original sentence?**

I chose the test words before running either tool. The code kept the expected form from both tools for 40 words and from PyOmorfi alone for 13. PyVoikko had returned the expected form in all 13 cases. My code skipped those entries because they also listed the word’s parts. [Test words](fresh-queries.json) · [Comparison code](compare.py) · [Saved results](results.json)

A check of the saved PyVoikko output showed that keeping the full dictionary form and leaving out its parts would retain the expected form for **57 of 60 words**, up from **40 of 60**. [Compound audit](#what-the-compound-audit-found)

## One word, two outputs

I gave both tools *koulupäivän* from *rankan koulupäivän jälkeen* (“after a tough school day”). Its dictionary form is *koulupäivä* (“school day”). It’s a **compound**, a word made by joining two or more words. Here they are *koulu* (“school”) and *päivä* (“day”). [Annotated sentence](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu#L21446-L21451)

In [experiment #2](../02-fiwiki-query-expansion/README.md), the search kept the original word and added dictionary forms from PyOmorfi entries that listed a single form. For experiment #3, I kept that rule for PyOmorfi and decided in advance how to handle PyVoikko’s output. I wanted the code to pass the full word *koulupäivä* to search without also adding *koulu* and *päivä* as separate terms.

- **PyVoikko** returned one entry with *koulupäivä* in the whole-word field (`BASEFORM`) and *koulu* and *päivä* in a separate parts field (`COMPOUND_PARTS`). I set the filter to skip the entire entry when the parts field was filled, so it discarded the full form too. Since the fields are separate, the code could have kept *koulupäivä* and ignored the parts.
- **PyOmorfi** returned two entries. One listed *koulu* and *päivä*. The other listed *koulupäivä* on its own, so the filter kept it.

![Both tools return koulupäivä. PyVoikko gives it alongside the compound’s parts, so the filter skips that entry. PyOmorfi also gives it in a separate entry, so the filter keeps it.](koulupaivan-analyzer-outputs.svg)

[Recorded outputs for this word](results.json#L423-L475) · [Filter rules set before the comparison](PROTOCOL.md#analyzer-inputs-and-candidate-sets)

## Why it matters for search

Suppose someone types *koulupäivän* into a Finnish help center. If the article they need uses the dictionary form *koulupäivä* (“school day”), a search for *koulupäivän* alone can miss it. Adding *koulupäivä* gives the keyword search a way to match the article. To debug a miss like this, I’d check whether the analyzer suggested the right form and whether the search code kept it.

In retrieval-augmented generation (RAG), the pages that search finds can also become sources for an AI answer. [How RAG uses search](https://learn.microsoft.com/en-us/azure/foundry/concepts/retrieval-augmented-generation)

[Experiment #1](../01-fiwiki-retrieval/README.md) compared exact-word search with dictionary-form matching. Experiment #2 kept the article index fixed and changed which terms the search could try. This experiment looks at the preceding step in the pipeline, where the search code picks which dictionary forms to use.

## Voikko and Omorfi

| Project | What it does |
| --- | --- |
| Voikko | Finnish language software that grew out of spell-checking. It analyzes word forms and supports spelling, grammar checking, and hyphenation. [Voikko project](https://voikko.puimula.org/) |
| Omorfi | An open Finnish lexicon and set of language tools. It can work back from an inflected word such as *koulupäivän* to its dictionary form or generate inflected forms from a dictionary entry. [Omorfi project](https://flammie.github.io/omorfi/) |

I tested the Python packages PyVoikko 0.6 and PyOmorfi 1.0.1 and pinned the checksums of their bundled models. [PyVoikko](https://pypi.org/project/pyvoikko/0.6/) · [PyOmorfi](https://pypi.org/project/pyomorfi/1.0.1/)

## How I tested it

I chose 60 inflected forms of singular common nouns from the Finnish-FTB test set, a collection of annotated Finnish sentences. The sample had 15 words in each of four grammatical cases. I gave both tools each word on its own and checked whether their accepted forms included the dictionary form annotated in the source sentence. Other candidates can be valid readings of the word in isolation. I reported the eight search words from experiment #1’s misses separately as diagnostic examples.

Capitalization can change what the tools return, so I tried each word as written and in lowercase when that changed it. For one of the eight earlier searches, I tried both *Unionissa* and *unionissa*. The code kept eligible suggestions made up of letters and counted different capitalizations of the same form as one suggestion. A word could still have several distinct suggestions if they came from separate entries that passed the rule. I saved the entries the filter considered, including the ones it skipped. [Selection code](select_queries.py) · [Exact rules by analyzer](PROTOCOL.md#how-the-saved-run-applied-the-rules)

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

That rule would keep the expected form for **57 of 60 words**, up from **40 of 60**. It recovers the expected form in all 13 cases where only PyOmorfi’s form passed, and in four cases where neither passed. This is a check of how many expected forms the code would pass to search. Its effect on article ranks and relevance is an open question. [Compound audit](results.json#L178-L185)

### An earlier ranking example from experiment #2

For *Unionissa* (“in the union”), both tools offered *unioni*. PyOmorfi also offered *Union* as a name. In experiment #2, the search used that extra form as lowercase *union*. It matched the English name of the International Union of Pure and Applied Chemistry, whose page ranked first. The intended article, *Unioni*, came second. [Saved ranking from experiment #2](../02-fiwiki-query-expansion/results.json#L5581-L5624) · [Analyzer outputs for Unionissa](results.json#L3623-L3694)

## Open question about compounds

Would keeping the full dictionary form PyVoikko returns alongside a compound breakdown improve search results? A possible follow-up would compare the two rules with the analyzer, article index, and ranker fixed. On new Finnish compound searches, I’d check whether intended pages move up and review any added results for relevance. I’d also check whether searches that already work still find the right pages.

## Reproduce the comparison

Set up the pinned Python environment from experiment #1 and run from the repository root. The replay uses the committed test words and earlier results, so it can run without the Wikipedia dump. [Python environment setup](../01-fiwiki-retrieval/REPRODUCE.md#1-set-up-the-environment)

```sh
base=experiments/01-fiwiki-retrieval
study=experiments/03-finnish-analyzers
run_dir=$(mktemp -d)
PYTHONPATH="$base/work" "$base/.venv/bin/python" -B "$study/compare.py" \
  --output "$run_dir/results.json"
cmp "$study/results.json" "$run_dir/results.json"
```

To regenerate the test words, place the pinned `fi_ftb-ud-test.conllu` at `$base/downloads/reference-ftb/fi_ftb-ud-test.conllu` and run the selector using the shell variables from the previous block. It verifies the source checksum and runs without either analyzer. [Pinned Finnish-FTB test file](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu)

```sh
python3.12 "$study/select_queries.py" --output "$run_dir/fresh-queries.json"
cmp "$study/fresh-queries.json" "$run_dir/fresh-queries.json"
```

## Next experiments

Experiment #4 compares Finnish tokenization and tests dense retrieval against the original BM25 runs. In #5, I used the Estonian analyzer Vabamorf for a dictionary-form search on Estonian Wikipedia. [Experiment #4](../04-fiwiki-tokenization-dense/README.md) · [Experiment #5](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)
