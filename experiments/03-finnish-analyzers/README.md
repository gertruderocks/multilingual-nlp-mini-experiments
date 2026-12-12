# Mini-experiment #3 · Comparing two Finnish word analyzers

A Finnish search for *koulupäivän* can miss documents that use *koulupäivä*, the dictionary form for “school day.” A **word analyzer** reads the word as written and suggests possible dictionary forms. It can also identify grammatical endings and show how a compound word is put together.

**When Voikko and Omorfi analyze the same Finnish word, does the search rule keep the expected dictionary form from both?**

For 13 of the 60 test words, both tools found the expected form. The search rule kept it from PyOmorfi and dropped it from PyVoikko because PyVoikko returned it alongside a breakdown of the compound.

## Why it matters

If a Finnish help center misses a useful article, the problem can start before any results are ranked. The analyzer suggests forms, the search code decides which ones to use, and the ranking step orders the documents that match. Knowing where a form drops out helps a team decide whether to change the analyzer or how the search code uses its output. The same decision matters when search supplies the sources for an AI answer, as in retrieval-augmented generation (RAG). [How RAG uses search](https://learn.microsoft.com/en-us/azure/foundry/concepts/retrieval-augmented-generation)

## One word, two outputs

The example comes from the phrase *rankan koulupäivän jälkeen* (“after a tough school day”). I gave each tool just *koulupäivän*. In the source sentence, its dictionary form is *koulupäivä*, a compound of *koulu* (“school”) and *päivä* (“day”). [Annotated sentence](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu#L21446-L21451)

![Given koulupäivän, PyVoikko returned koulupäivä and its parts in the same reading, which the rule skipped. PyOmorfi also gave koulupäivä on its own, which the rule kept.](koulupaivan-analyzer-outputs.svg)

The rule from [experiment #2](../02-fiwiki-query-expansion/README.md) looks for a dictionary form that the analyzer offers on its own. PyVoikko puts the whole form and the parts together in one reading, so the rule skips that reading. PyOmorfi offers the parts in one reading and *koulupäivä* on its own in another, so the rule keeps the standalone form. [Recorded outputs for this word](results.json#L423-L475)

## The two tools

| Project | What it does |
| --- | --- |
| Voikko | Finnish language software that began as a spell checker for OpenOffice and LibreOffice. It also checks grammar, supports hyphenation, and analyzes word forms for uses such as search. [Voikko project](https://voikko.puimula.org/) |
| Omorfi | An open Finnish language resource with a lexicon and tools that analyze words and generate their inflected forms. For example, an analyzer can work back from *koulupäivän* to *koulupäivä*, and a generator can produce forms such as *koulupäivän* from *koulupäivä*. [Omorfi project](https://flammie.github.io/omorfi/) |

I tested the Python packages PyVoikko 0.6 and PyOmorfi 1.0.1 with their bundled models. [PyVoikko](https://pypi.org/project/pyvoikko/0.6/) · [PyOmorfi](https://pypi.org/project/pyomorfi/1.0.1/)

## What I tested

[Experiment #1](../01-fiwiki-retrieval/README.md) tried matching one dictionary form at a time. Experiment #2 kept the original word and added several possible dictionary forms, with Omorfi as the analyzer. Here I compared what each tool offered to that same search rule. The measure is dictionary-form coverage before any document search or ranking.

I saved 60 inflected common nouns from Finnish-FTB before running either tool, with 15 words in each of four grammatical cases. For each word, I checked whether the forms that passed the rule included the dictionary form annotated in the original sentence. I also recorded whether the tools offered the same set of forms. I used the eight earlier missed searches as separate examples to inspect. [Test words](fresh-queries.json) · [Protocol](PROTOCOL.md) · [Comparison code](compare.py)

## Results

| Whose accepted forms included the one annotated in the sentence? | Words out of 60 |
| --- | ---: |
| Both | 40 |
| PyVoikko only | 0 |
| PyOmorfi only | 13 |
| Neither | 7 |

After applying the rule, both tools yielded the same form or forms for 34 words. For another six words, their sets shared at least one form. Only one tool yielded a usable form for 13 words, and neither did for seven. Extra candidates can reflect other valid interpretations of a word read without its sentence. [Saved results by word and grammatical case](results.json)

### What I found in the discarded readings

After the first comparison, I checked the original PyVoikko outputs. It had supplied the expected dictionary form with a compound breakdown in all 13 cases where only PyOmorfi’s form passed the rule, and in four of the seven cases where neither tool’s form passed. Accepting the full form from these PyVoikko readings would raise its count from 40 to 57 of 60. This follow-up check shows how much the result for PyVoikko depends on how the code handles compounds. [Compound audit](results.json)

### How a difference can show up in search results

For *Unionissa* (“in the union”), both tools offered *unioni*. PyOmorfi also offered *Union*. In experiment #2, searching for that extra form brought a chemistry organization to the top of the results because its English name contains *union*. The intended article, *Unioni*, came second. The two analyzers can agree on the form you want and still give the search different words to try. [Search results for Unionissa in experiment #2](../02-fiwiki-query-expansion/README.md) · [Eight earlier search words](results.json)

## Reproduce the comparison

Use the pinned Python environment from experiment #1. Run from the repository root. The saved test words are included, so this replay needs no Wikipedia dump. [Environment setup](../01-fiwiki-retrieval/REPRODUCE.md)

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
