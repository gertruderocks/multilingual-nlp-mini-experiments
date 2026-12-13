<a name="mini-experiment-8--what-token-counts-miss-in-finnish-and-estonian"></a>

# Mini-experiment 08 · What token counts miss in Finnish and Estonian

I tested a diagnostic question for search teams comparing tokenizers. **Can two subword tokenizers emit the same number of tokens for an inflected word form and still split it differently?** This happened on two Estonian examples in a sample of 32 Finnish and Estonian noun pairs. In both cases, the E5 tokenizer put the start of the case suffix at a token boundary. The FinBERT tokenizer kept it inside a token. [Saved results](results.json#L82-L96)

## One word, two splits

Subword tokenization can split a word into smaller units from the tokenizer’s vocabulary. For Estonian *juunis* (“in June”), the final *-s* is the inessive case suffix and expresses “in.” The tokenizer outputs below show where that suffix starts. In these token labels, `▁` marks a word start and `##` marks a continuation. The character spans index the normalized input. [Saved *juunis* tokens and character positions](results.json#L2029-L2120) · [Hugging Face tokenization algorithms](https://github.com/huggingface/transformers/blob/main/docs/source/en/tokenizer_summary.md)

| Tokenizer | Token labels for *juunis* | Character spans [start, end) | Start of *-s* |
| --- | --- | --- | --- |
| Multilingual E5-small | `▁juuni` + `s` | [0, 5), [5, 6) | At a token boundary |
| Cased FinBERT | `juu` + `##nis` | [0, 3), [3, 6) | Inside the second token |

## How I ran the check

I froze 20 Finnish and 12 Estonian pairs from earlier search experiments. Each pair contains a **lemma**, or dictionary headword, and a singular inessive form attested in a treebank. I lowercased the word forms, applied Unicode NFC normalization, and supplied each form in isolation. [Finnish pairs](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Estonian pairs](../05-etwiki-retrieval/fixture.json)

I ran the tokenizer components pinned in 04. Multilingual E5-small is an embedding model. FinBERT was trained on Finnish text and serves as the Finnish-trained comparison point for both samples. The diagnostic measures alignment between a token boundary and the written case suffix. A retrieval evaluation would separately measure whether a candidate search system returns relevant results. [E5 model card](https://huggingface.co/intfloat/multilingual-e5-small) · [FinBERT training and vocabulary](https://turkunlp.org/FinBERT/) · [Tokenizer revisions](../04-fiwiki-tokenization-dense/PROTOCOL.md#tokenization)

I saved each token’s label and character offsets and compared the token count for each word form. For the inflected form, I checked whether the first character of the written case suffix falls at a token boundary or inside a token. Both tokenizers received the same 32 pairs. [Frozen inputs](fixture.json) · [Measurement protocol](PROTOCOL.md) · [Comparison code](compare.py)

## What I found

I compared ending positions only when both tokenizers gave usable character spans for the same inflected word. Within those cases, I checked how often equal token counts hid a difference in where the ending began. [Saved comparison counts](results.json#L82-L96)

| Language | Inflected words | Usable spans from both | Equal token counts with usable spans | Equal counts, different alignment at the ending |
| --- | ---: | ---: | ---: | ---: |
| Finnish | 20 | 17 | 2 | 0 |
| Estonian | 12 | 11 | 5 | 2 |

The two Estonian word forms were *juunis* and *rannas*. Four outputs from the E5 tokenizer had overlapping character spans. In those cases it emitted the separate `▁` marker with a span that overlapped the next token. I kept the token count and left the suffix alignment unclassified. [Saved *rannas* comparison](results.json#L2821-L2910) · [Example of overlapping spans](results.json#L2381-L2470)

Within each lemma and inessive pair, I also counted how often the inessive used more tokens. The E5 tokenizer used more in 13 of 20 Finnish pairs and 7 of 12 Estonian pairs. The FinBERT tokenizer used more in 4 of 20 Finnish pairs and 3 of 12 Estonian pairs. [Counts by tokenizer and language](results.json#L31-L81)

## How I’d use the check in a release review

I’d keep a small set of word-form pairs and their expected tokenizer outputs as a regression fixture. When comparing the current model and tokenizer with a candidate model and its tokenizer, I’d record token counts, labels, and offsets. If a search result changes, those records let a teammate check whether segmentation changed before investigating the rest of the search pipeline.

The 32 isolated word pairs came from earlier Wikipedia-title retrieval tests. They provide fixed cases for a component check.

## Reproduce the comparison

Run this from the repository root with Bash and Python 3.12. The setup uses the pinned dependencies and tokenizer file checks from 04. The asset command fetches tokenizer files and configuration only. Each `cmp` is silent when the regenerated file matches the saved file byte for byte.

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

For a Finnish and Estonian rollout decision, I’d compare the current system with a candidate intended to support both languages. I’d use representative, de-identified queries in their normal format, judge the relevance of the results, and measure input token counts and truncation. The tokenizer report would help explain results from that evaluation.
