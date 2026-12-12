# Mini-experiment #8 · What token counts miss in Finnish and Estonian

I tested what a count-only check would miss when a search team compares tokenizers. On two Estonian words in a sample of 32 Finnish and Estonian noun pairs, **both tokenizers produced two pieces and split the word at different points.** One tokenizer put the start of the grammatical ending at a token boundary. The other kept it inside a token. [Saved results](results.json#L82-L96)

## One word, two splits

A tokenizer breaks text into pieces a model can process. For Estonian *juunis* (“in June”), the final *-s* expresses “in.” E5 put a break before the *s*. FinBERT grouped the *s* with the preceding letters. The table shows the spans of the original word that each token covers. [Saved *juunis* tokens and character positions](results.json#L2029-L2120)

| Tokenizer | Pieces of *juunis* | Start of *-s* |
| --- | --- | --- |
| Multilingual E5-small | `juuni` + `s` | At a token boundary |
| Cased FinBERT | `juu` + `nis` | Inside the second token |

## How I ran the check

I froze 20 Finnish and 12 Estonian pairs from earlier search experiments. Each pair contains a dictionary form and an attested singular **inessive**, a grammatical form that expresses “in” in this test. I lowercased both languages, applied Unicode NFC normalization, and supplied each word in isolation. I used the same pinned tokenizers as in #4. FinBERT is a Finnish-trained reference point that I ran on both samples. [Finnish pairs](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Estonian pairs](../05-etwiki-retrieval/fixture.json) · [Tokenizer revisions](../04-fiwiki-tokenization-dense/PROTOCOL.md#tokenization)

I saved each token’s label and character span and compared the number of pieces per word. For the inflected form, I checked whether the first character of the grammatical ending falls at a token boundary or inside a token. The comparison uses the same 32 pairs for both tokenizers. [Frozen inputs](fixture.json) · [Measurement protocol](PROTOCOL.md) · [Comparison code](compare.py)

## What I found

I compared ending positions only when both tokenizers gave usable character spans for the same inflected word. Within those cases, I checked how often equal token counts hid a difference in where the ending began. [Saved comparison counts](results.json#L82-L96)

| Language | Inflected words | Usable spans from both | Equal token counts with usable spans | Equal counts, different alignment at the ending |
| --- | ---: | ---: | ---: | ---: |
| Finnish | 20 | 17 | 2 | 0 |
| Estonian | 12 | 11 | 5 | 2 |

The two Estonian words were *juunis* and *rannas*. Four E5 outputs had overlapping spans. In those cases E5 emitted a separate opening marker whose span overlapped the next token. I kept the token count and left the ending position unclassified. [Saved *rannas* comparison](results.json#L2821-L2910) · [Example of overlapping spans](results.json#L2381-L2470)

Within each dictionary-form and inessive pair, I also counted how often the inessive needed more tokens. E5 used more in 13 of 20 Finnish pairs and 7 of 12 Estonian pairs. FinBERT used more in 4 of 20 Finnish pairs and 3 of 12 Estonian pairs. [Counts by tokenizer and language](results.json#L31-L81)

## How I’d use the check in a release review

I’d keep these word pairs and their expected tokenizer outputs in a regression suite. On a candidate release, I’d report which words changed, their old and new counts and spans, and any spans the check couldn’t interpret. A different split is a review item. I’d use the saved pieces to reproduce it and check whether it changes search behavior.

The 32 isolated word pairs came from earlier Wikipedia-title retrieval tests. They provide fixed cases for a component check.

## Reproduce the comparison

Run this from the repository root with Bash and Python 3.12. The setup uses the pinned dependencies and tokenizer file checks from #4. The asset command fetches tokenizer files and configuration only. Each `cmp` is silent when the regenerated file matches the saved file byte for byte.

```sh
(
  set -e
  prior=experiments/04-fiwiki-tokenization-dense
  study=experiments/08-fi-et-tokenization
  run_dir=$(mktemp -d)
  python3.12 -m venv "$run_dir/.venv"
  python="$run_dir/.venv/bin/python"
  "$python" -m pip install -r "$prior/requirements.txt"
  "$python" -B "$study/compare.py" freeze "$run_dir/fixture.json"
  cmp "$study/fixture.json" "$run_dir/fixture.json"
  "$python" -B "$prior/encode.py" --assets "$run_dir/models" --tokenizers-only
  "$python" -B "$study/compare.py" score --assets "$run_dir/models" \
    --fixture "$run_dir/fixture.json" --output "$run_dir/results.json"
  cmp "$study/results.json" "$run_dir/results.json"
  printf 'Verified results in %s\n' "$run_dir"
)
```

I verified the replay on Apple silicon macOS with a provisioned Python 3.12 environment and cached, checksum-verified tokenizer files. [Frozen fixture](fixture.json) · [Full comparison output](results.json)

## Next steps

For a rollout decision, I’d compare the current and candidate releases on representative, de-identified queries in their normal format. I’d judge the relevance of the returned results and measure input token counts and truncation. The fixed cases in this study give the team a way to reproduce and inspect tokenizer changes during that review.
