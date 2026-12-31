<a name="mini-experiment-3--comparing-two-finnish-word-analyzers"></a>
<a name="mini-experiment-03--comparing-two-finnish-word-analyzers"></a>
<a name="mini-experiment-03--comparing-two-finnish-morphological-analyzers"></a>

# Why a Finnish search filter dropped the right word

**Meghan MacKrell** · Finnish search · Experiment 03 · December 2026

[Illustrated case study (PDF, 3 pages)](Meghan-MacKrell-Finnish-Search-Filters.pdf) · [Original research write-up](https://github.com/gertruderocks/multilingual-nlp-mini-experiments/blob/fc249eeba477adc7073b41e4549faa01499856c6/experiments/03-finnish-analyzers/README.md) · [Test protocol](PROTOCOL.md)

Suppose a reader copies *tuoteselosteessa* (“in the product description”) into a search box. The document they need uses *tuoteseloste* (“product description”). How can search connect the two forms?

I gave *tuoteselosteessa* to two Finnish language tools. Both found *tuoteseloste*. **Only one answer passed my filter.**

PyVoikko listed *tuoteseloste* alongside its parts, *tuote* and *seloste*. My filter skipped that whole entry. PyOmorfi also listed *tuoteseloste* separately, so my filter kept it.

When I checked the saved output for 60 Finnish words, I found 17 cases where the filter had dropped the expected dictionary form for the same reason. The revised PyVoikko rule would have kept the expected form for **57 of 60 words, up from 40**. Whether that helps readers find the right document still needs testing.

[See the product description example](results.json#L1664-L1717) · [Check the original Finnish sentence](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu#L2663-L2667) · [See the proposed documentation test](#how-i-would-test-this-with-technical-documentation)

## One word, two outputs

A **compound** combines words. For example, *koulu* (“school”) and *päivä* (“day”) form *koulupäivä* (“school day”). In the phrase *rankan koulupäivän jälkeen* (“after a tough school day”), the word takes the form *koulupäivän*.

I wanted search to keep the word the reader typed and add the dictionary form, or **lemma**, *koulupäivä*. Adding *koulu* and *päivä* separately could bring in pages about any school or any day.

![Both tools found koulupäivä. PyVoikko returned it with the parts koulu and päivä in a single entry, which the filter skipped. PyOmorfi also returned koulupäivä in a separate entry, which the filter kept.](finnish-compound-filter.svg)

- **PyVoikko** listed *koulupäivä* in the whole-word field (`BASEFORM`) and *koulu* and *päivä* in a separate field (`COMPOUND_PARTS`). To exclude the parts, my filter skipped the entire entry. That also removed the whole word.
- **PyOmorfi** returned two entries. My filter skipped the entry containing *koulu* and *päivä* but kept the one containing only *koulupäivä*.

<a name="why-it-matters-for-search"></a>

**What I’d change.** Keep the whole word from PyVoikko’s `BASEFORM` field even when the tool also lists the parts. Leave those parts out of the search. The original term *koulupäivän* would stay in the query either way.

[Source sentence](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu#L21445-L21450) · [Test-case annotation](fresh-queries.json#L54-L60) · [Recorded outputs](results.json#L423-L475) · [Original graphic](koulupaivan-analyzer-outputs.svg) · [Filter rules](PROTOCOL.md#analyzer-inputs-and-candidate-sets)

## What I found across 60 Finnish words

I gave each tool one word at a time, without its sentence. I then checked whether my filter kept the dictionary form that matched the word’s use in the original sentence. I counted a word once if the expected form was among the choices, even if the filter kept other forms too.

With the rules I set before the test, the filter kept the expected form for **40 of 60 words with PyVoikko** and **53 of 60 with PyOmorfi**. These figures describe the tools and filters working together.

### What the compound audit found

After the comparison, I checked the entries my PyVoikko filter had skipped. In **17 of the 20 missed cases**, PyVoikko had already supplied the expected form. In the remaining three, I found no matching form in the saved output.

![Each mark represents one of 60 words. The original PyVoikko filter kept 40 expected forms. The proposed rule would recover 17 more, bringing the total to 57. Three would still be missing.](finnish-compound-audit.svg)

The 17 include all 13 cases where only the PyOmorfi filter kept the expected form and four of the seven where neither filter did. I checked the revised rule against the same saved output. I did not measure document rankings or how quickly a reader could complete a task.

[Compound audit](results.json#L178-L185) · [Original comparison](#results) · [View the code](compare.py)

## What else would the filter keep?

In one [Finnish sentence](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-test.conllu#L15869-L15872), the speaker describes trying the central locking system and the power windows in a car. The word *keskuslukitusta* refers to the locking system. Without the sentence, PyVoikko offered two possible interpretations.

| Dictionary form | Meaning | How it fits the sentence |
| --- | --- | --- |
| *keskuslukitus* | Central locking | The noun used in the sentence |
| *keskuslukittu* | Centrally locked | An adjective that could fit a different sentence |

The original filter dropped both. The revised rule would keep both. Would the extra term help someone find instructions for the locking system, or would it bring up pages that merely describe something as centrally locked?

[Compare both interpretations](results.json#L1317-L1391)

<a name="open-question-about-compounds"></a>

## How I would test this with technical documentation

**Proposed test.** A technician needs the current work instruction for checking a vehicle’s central locking system. The training material uses *keskuslukitus*. The technician might type *Miten testaan keskuslukitusta?* (“How do I test the central locking system?”). I’d use this example for a trial run. For the comparison, I’d choose Finnish compounds from the team’s manuals that weren’t among the 60 test words.

1. **Identify the approved instruction.** Confirm the task and model with the engineer responsible for the procedure. Record the approved instruction’s document number and revision. Check that the training material links to that version.
2. **Collect technicians’ search terms.** Describe the task without showing the document title or suggesting keywords. Ask technicians what they would type and record their exact wording. Include searches that already find the approved instruction.
3. **Compare the two filters.** Run each query twice, changing only the PyVoikko filter. Keep the analyzer, documents and ranking method fixed. Record which terms each rule adds, the first result and the rank of the approved instruction.
4. **Review the results.** Compare the first ten results for each query. Ask the engineer to review new or missing documents for relevance. Flag any guide for the wrong model or any obsolete revision that outranks the approved instruction.
5. **Observe the choice.** Give technicians comparable tasks with each version. Vary which version they try first. Record which document they choose, which model and revision they identify, and how long they take. Ask what guided their decision.

**Decision.** I’d recommend the new rule only if more technicians choose the approved instruction and existing searches still work. If a guide for another model or an outdated revision ranks higher than the approved instruction, I’d investigate and retest.

The vehicle task is hypothetical. This study tested individual Finnish words. It did not involve technicians, equipment manuals or a live search service.

<a name="how-i-tested-it"></a>

## How I conducted the experiment

I selected 60 inflected forms of singular common nouns from Finnish-FTB, a collection of annotated Finnish sentences. I chose 15 words in each of four grammatical cases (genitive, partitive, inessive and illative). The selection script excluded words and reference lemmas from earlier tests. I recorded the sentence and token IDs for each word before running either tool.

Both tools are **morphological analyzers**. They propose dictionary forms and grammatical features for a word. I tested the recorded spelling and, when different, the spelling after Unicode **case folding**, which standardizes capitalization for matching. For example, I tested both *Unionissa* and *unionissa* (“in the union”) in a separate check of eight earlier searches.

I kept eligible whole words made up of letters, normalized them and removed duplicates. I saved the entries the filters considered, including those they rejected. A word without its sentence can have several valid interpretations. I measured whether the expected form survived and, separately, whether the two sets of retained forms agreed.

[Test words](fresh-queries.json) · [Selection code](select_queries.py) · [Comparison code](compare.py) · [Exact rules by analyzer](PROTOCOL.md#how-the-saved-run-applied-the-rules) · [Universal Dependencies morphology](https://universaldependencies.org/u/overview/morphology.html)

### Results

| Where the reference lemma passed the filter | Words out of 60 |
| --- | ---: |
| Both | 40 |
| PyVoikko only | 0 |
| PyOmorfi only | 13 |
| Neither | 7 |

For 34 words, the filters returned identical nonempty sets. For six more, the sets overlapped. For 13 words, one set was empty. For seven, both were empty. I report the eight diagnostic words from Experiment 01 separately. They do not count toward the 60.

[Results by word and grammatical case](results.json) · [What the compound audit found](#what-the-compound-audit-found)

### Voikko and Omorfi

| Project | What it does |
| --- | --- |
| Voikko | Finnish language software that grew out of spell-checking. It analyzes word forms and supports spelling, grammar checking, and hyphenation. [Voikko project](https://voikko.puimula.org/) |
| Omorfi | Open Finnish morphological resources and tools for analyzing word forms and generating inflections. [Omorfi project](https://github.com/flammie/omorfi) |

I tested the Python packages PyVoikko 0.6 and PyOmorfi 1.0.1 and pinned the checksums of their bundled models. [PyVoikko](https://pypi.org/project/pyvoikko/0.6/) · [PyOmorfi](https://pypi.org/project/pyomorfi/1.0.1/)

## Reproduce the comparison

Clone the full repository. Follow [step 1 of the Python environment setup](../01-fiwiki-retrieval/REPRODUCE.md#1-set-up-the-environment) in Experiment 01, then return to the **repository root**. The comparison uses the committed test words and earlier results. You can skip the Wikipedia download.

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

Each `cmp` command prints nothing if the two files match. The replay reproduces the original comparison and the audit. In a separate test of the proposed rule, I’d use *koulupäivän* to check that the filter keeps *koulupäivä* and excludes *koulu* and *päivä* when they appear only as parts.

## Related experiments and original research

[Original research write-up](https://github.com/gertruderocks/multilingual-nlp-mini-experiments/blob/fc249eeba477adc7073b41e4549faa01499856c6/experiments/03-finnish-analyzers/README.md) · [Original comparison graphic](koulupaivan-analyzer-outputs.svg) · [Study protocol](PROTOCOL.md)

[Experiment 01](../01-fiwiki-retrieval/README.md) compared search rankings with and without dictionary forms. [Experiment 02](../02-fiwiki-query-expansion/README.md) tested adding candidate forms to a query. Experiment 03 examines the earlier step of selecting those forms. The same check can help trace which terms a search system uses when it supplies documents to an AI assistant. [How retrieval-augmented generation uses search](https://learn.microsoft.com/en-us/azure/foundry/concepts/retrieval-augmented-generation)

<a name="an-earlier-ranking-example-from-experiment-2"></a>

### An earlier ranking example from experiment 02

For *Unionissa*, both tools offered *unioni*. PyOmorfi also offered *Union* as a name. In experiment 02, the search used that extra form as lowercase *union*. It matched the English name of the International Union of Pure and Applied Chemistry, whose page ranked first. The assigned article, *Unioni*, came second. [Saved ranking from experiment 02](../02-fiwiki-query-expansion/results.json#L5581-L5624) · [Analyzer outputs for Unionissa](results.json#L3623-L3694)

### Next experiments

Experiment 04 compares how models split Finnish words into tokens and tests embedding-based search against the original keyword runs. In 05, I used the Estonian morphological analyzer Vabamorf to select lemmas for keyword search on Estonian Wikipedia. [Experiment 04](../04-fiwiki-tokenization-dense/README.md) · [Experiment 05](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)
