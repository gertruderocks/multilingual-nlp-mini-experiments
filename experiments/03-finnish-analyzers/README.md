# Mini Experiment #3 · Comparing Finnish dictionary-form candidates

When a search engine has to look up a Finnish word, two analyzers can offer different dictionary forms for the same input. Do both include the dictionary form used in an independently annotated sentence? Do they also offer different alternatives that a search might try?

I compared PyVoikko and PyOmorfi on 60 inflected common nouns from Finnish-FTB after saving the query set. I used four grammatical cases and tested each word in isolation. The eight searches that prompted the comparison appear in a separate diagnostic set. [Fixed query set](fresh-queries.json) · [Protocol](PROTOCOL.md)

## What the first run found

Under the whole-word rule from experiment #2, both analyzers included the attested dictionary form for 40 of the 60 new words. PyOmorfi alone supplied it for 13, and neither supplied it for seven.

| Which candidate set included the attested form? | Fresh words |
| --- | ---: |
| Both analyzers | 40 |
| PyVoikko only | 0 |
| PyOmorfi only | 13 |
| Neither analyzer | 7 |

The usable sets were identical and nonempty for 34 words. They overlapped for six. One set was empty for 13 words, and both were empty for seven. [Saved comparison](results.json)

### The compound rule affected the result

For *koulupäivän*, PyVoikko supplied the dictionary form *koulupäivä* together with a compound breakdown into *koulu* and *päivä*. The comparison’s rule excluded that reading. PyOmorfi offered a split reading too, plus a separate reading that supplied *koulupäivä* as a single form.

A check after the first run found this distinction in all 13 of the apparent PyOmorfi-only cases. In total, 17 of the forms missing from PyVoikko’s primary results were present as base forms in its excluded compound readings. Counting those base forms would give PyVoikko 57 of 60. This extra check uses PyVoikko’s returned base-form field and tells us how much the comparison depends on the rule for accepting compounds. [Compound audit and per-word readings](results.json)

### What the earlier searches showed

Both analyzers included *unioni* for `Unionissa`. PyOmorfi also offered `Union`, the extra term that matched the chemistry organization in experiment #2. Agreement on the attested form can coexist with a difference that matters to search. [Experiment #2](../02-fiwiki-query-expansion/README.md) · [Eight diagnostic cases](results.json)

These figures describe the pinned Python analyzers, their bundled models, and the selected Finnish-FTB words. The study tests whether an analyzer includes the lemma attested in context. Extra candidates can be valid readings of the isolated word.

## Replay

Use the pinned Python environment from experiment #1. The replay below uses the saved query fixture and needs no Wikipedia dump. Run from the repository root.

```sh
base=experiments/01-fiwiki-retrieval
study=experiments/03-finnish-analyzers
run_dir=$(mktemp -d)
PYTHONPATH="$base/work" "$base/.venv/bin/python" -B "$study/compare.py" \
  --output "$run_dir/results.json"
cmp "$study/results.json" "$run_dir/results.json"
```

To regenerate the fixture, use the pinned Finnish-FTB test file at `$base/downloads/reference-ftb/fi_ftb-ud-test.conllu` and run `python3.12 "$study/select_queries.py" --output "$run_dir/fresh-queries.json"`. The selector verifies the file checksum and runs without either analyzer. [Pinned Finnish-FTB source](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746) · [Pinned Python environment](../01-fiwiki-retrieval/REPRODUCE.md)
