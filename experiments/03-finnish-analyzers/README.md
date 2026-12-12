# Mini-experiment #3 · Comparing two Finnish word analyzers

I ran a standalone comparison of two Finnish **word analyzers** using the Python packages PyVoikko and PyOmorfi. Each analyzer suggests dictionary forms for the word you give it. I fed both tools the same words and used a filter to decide which suggestions a search could use. The test stops at that list of suggestions, before retrieving or ranking any articles.

**How often did the filter keep the dictionary form that fits the sentence the word came from?**

I saved 60 Finnish test words before running either tool. The filter kept the expected form from both tools for 40 words and from PyOmorfi alone for 13. When I checked the discarded output, I found that PyVoikko had returned the expected form in all 13 of those cases. [Test words](fresh-queries.json) · [Comparison code](compare.py) · [Saved results](results.json)

## One word, two outputs

I gave both tools *koulupäivän* from *rankan koulupäivän jälkeen* (“after a tough school day”). Its dictionary form is *koulupäivä* (“school day”). It’s a **compound**, a word made by joining two or more words. Here they are *koulu* (“school”) and *päivä* (“day”). [Annotated sentence](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu#L21446-L21451)

In [experiment #2](../02-fiwiki-query-expansion/README.md), I kept the word as typed and added dictionary forms listed on their own. Adding *koulu* or *päivä* separately could bring in pages about school or days in general. I carried that whole-word rule into this test and specified how it would handle each library’s output.

- **PyVoikko** returned one entry with *koulupäivä* in the whole-word field (`BASEFORM`) and *koulu* and *päivä* in a separate parts field (`COMPOUND_PARTS`). I deliberately set the filter to skip the entire entry whenever the parts field was filled. That also discarded the full form in the other field.
- **PyOmorfi** returned two entries. One listed *koulu* and *päivä*. The other listed *koulupäivä* on its own, so the filter kept it.

![Both tools return koulupäivä. PyVoikko gives it alongside the compound’s parts, so the filter skips that entry. PyOmorfi also gives it in a separate entry, so the filter keeps it.](koulupaivan-analyzer-outputs.svg)

[Recorded outputs for this word](results.json#L423-L475) · [Filter rules set before the comparison](PROTOCOL.md#analyzer-inputs-and-candidate-sets)

## Why it matters for search

A Finnish help center can miss a useful article because a dictionary form drops out before the system ranks any results. Tracing where that happens tells the team whether to investigate the analyzer or the code that reads its output. The same decision matters in retrieval-augmented generation (RAG), where the pages search retrieves can become sources for an AI answer. [How RAG uses search](https://learn.microsoft.com/en-us/azure/foundry/concepts/retrieval-augmented-generation)

[Experiment #1](../01-fiwiki-retrieval/README.md) compared exact-word search with dictionary-form matching. Experiment #2 kept the article index fixed and changed which terms the search could try. This experiment looks at the preceding step in the pipeline, where the search code picks which dictionary forms to use.

## Voikko and Omorfi

| Project | What it does |
| --- | --- |
| Voikko | Finnish language software that grew out of spell-checking. It analyzes word forms and supports spelling, grammar checking, and hyphenation. [Voikko project](https://voikko.puimula.org/) |
| Omorfi | An open Finnish lexicon and set of language tools. It can work back from an inflected word such as *koulupäivän* to its dictionary form or generate inflected forms from a dictionary entry. [Omorfi project](https://flammie.github.io/omorfi/) |

I tested the Python packages PyVoikko 0.6 and PyOmorfi 1.0.1 and pinned the checksums of their bundled models. [PyVoikko](https://pypi.org/project/pyvoikko/0.6/) · [PyOmorfi](https://pypi.org/project/pyomorfi/1.0.1/)

## How I tested it

I chose 60 inflected forms of singular common nouns from the Finnish-FTB test set, a collection of annotated Finnish sentences. The sample had 15 words in each of four grammatical cases. I gave both tools each word on its own and checked whether their accepted forms included the dictionary form annotated in the source sentence. Other candidates can be valid readings of the word in isolation.

The Python comparison records each recognized reading, which forms passed, and why the code skipped the others. I used the eight searches missed in experiment #1 as separate diagnostic examples. [Selection code](select_queries.py) · [Protocol and analyzer-specific rules](PROTOCOL.md)

## Results

| Where the expected form passed the rule | Words out of 60 |
| --- | ---: |
| Both | 40 |
| PyVoikko only | 0 |
| PyOmorfi only | 13 |
| Neither | 7 |

For 34 words, both tools yielded the same form or forms. For six more, their accepted forms shared at least one candidate. With this rule, PyVoikko contributed the expected form for 40 words and PyOmorfi for 53. [Results by word and grammatical case](results.json)

### What the compound audit found

After the run, I checked the skipped PyVoikko readings. They contained the expected whole-word form for all 13 cases where only PyOmorfi’s form passed and four of the seven cases where neither passed. Counting the full form PyVoikko had already returned would raise its coverage from **40 to 57 of 60**. This follow-up calculation changes how the code treats one tool’s output and measures coverage before ranking. [Compound audit](results.json#L178-L185)

### How an extra form can affect ranking

For *Unionissa* (“in the union”), both tools offered *unioni*. PyOmorfi also offered *Union* as a name. In experiment #2, the search used that extra form as lowercase *union*. It matched the English name of the International Union of Pure and Applied Chemistry, whose page ranked first. The intended article, *Unioni*, came second. [Saved ranking from experiment #2](../02-fiwiki-query-expansion/README.md#one-search-two-rules) · [Analyzer outputs for Unionissa](results.json#L3623-L3694)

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

To regenerate the test words, place the pinned `fi_ftb-ud-test.conllu` at `$base/downloads/reference-ftb/fi_ftb-ud-test.conllu` and run the selector below. It verifies the source checksum and runs without either analyzer. [Pinned Finnish-FTB test file](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu)

```sh
python3.12 "$study/select_queries.py" --output "$run_dir/fresh-queries.json"
cmp "$study/fresh-queries.json" "$run_dir/fresh-queries.json"
```

## Next experiments

The series continues with **#4 · Examine tokenization and compare retrieval methods**, followed by **#5 · Apply the evaluation to Estonian**. [Series roadmap](../../README.md#next-studies) · [Study plans](../02-fiwiki-query-expansion/README.md#next-experiments)
