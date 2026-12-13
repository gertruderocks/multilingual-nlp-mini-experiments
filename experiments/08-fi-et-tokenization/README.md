<a name="mini-experiment-8--what-token-counts-miss-in-finnish-and-estonian"></a>

# Mini-experiment 08 · What token counts miss in Finnish and Estonian

When a search team upgrades an embedding model, a token count can stay the same even when the input to the model changes. I checked two pinned tokenizers on 32 Finnish and Estonian noun pairs. On two Estonian forms, both tokenizers emitted two tokens. One put the start of the case suffix at a token boundary, and the other put it inside a token. This gives a team a concrete regression check for token labels and character offsets alongside token counts. [Saved comparison](results.json#L82-L96)

## One word, two splits

Subword tokenization can split a word into smaller units from the tokenizer’s vocabulary. In Estonian *juunis* (“in June”), *-s* is the inessive case suffix and starts at character offset 5. The spans below are zero-based, with the start included and the end excluded. In these outputs, `▁` marks the start of the isolated word and `##` marks a continuation. [Saved *juunis* tokens and character positions](results.json#L2029-L2120) · [Hugging Face tokenization algorithms](https://github.com/huggingface/transformers/blob/main/docs/source/en/tokenizer_summary.md)

| Tokenizer | Token labels for *juunis* | Character spans [start, end) | Start of *-s* |
| --- | --- | --- | --- |
| Multilingual E5-small | `▁juuni` + `s` | [0, 5), [5, 6) | At a token boundary |
| Cased FinBERT | `juu` + `##nis` | [0, 3), [3, 6) | Inside the second token |

The same distinction appeared in *rannas* (“at the beach”). The E5 tokenizer split it as `▁ranna` + `s`. FinBERT split it as `rann` + `##as`. The Finnish form *ruuassa* (“in the food”) also took two tokens in each tokenizer, and in that case both put the start of *-ssa* inside the second token. [*Rannas* tokens](results.json#L2821-L2910) · [*Ruuassa* tokens](results.json#L628-L715)

## How I ran the check

I froze 20 Finnish and 12 Estonian pairs from earlier search experiments. Each pair contains a **lemma**, or dictionary headword, and a singular inessive form attested in a treebank. I lowercased the word forms, applied Unicode NFC normalization, and supplied each form in isolation. [Finnish pairs](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Estonian pairs](../05-etwiki-retrieval/fixture.json)

I used the pinned Unigram tokenizer from multilingual E5-small and the pinned WordPiece tokenizer from cased FinBERT, a Finnish-trained model. Both received the same normalized strings with special tokens omitted. The two configurations differ in vocabulary, training data, and tokenization algorithm, so I measured each tokenizer as a complete component. Only the tokenizer files and their configurations were loaded. [E5 model card](https://huggingface.co/intfloat/multilingual-e5-small) · [FinBERT training and vocabulary](https://turkunlp.org/FinBERT/) · [Tokenizer revisions](../04-fiwiki-tokenization-dense/PROTOCOL.md#tokenization)

I saved the token count, labels, and character offsets for each word form. For the inflected form, I checked whether the first character of the written case suffix falls at a token boundary or inside a token. [Frozen inputs](fixture.json) · [Measurement protocol](PROTOCOL.md) · [Comparison code](compare.py)

## What I found

I counted tokens for every form. I classified the suffix alignment only when the spans covered the whole inflected word in order, without overlaps or unknown tokens. The last column counts cases where the two tokenizers had equal counts and different suffix alignment. [Saved comparison counts](results.json#L82-L96) · [Offset checks](compare.py)

| Language | Inflected words | Equal token counts | Usable spans from both | Equal counts with usable spans | Different alignment among those equal counts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Finnish | 20 | 2 | 17 | 2 | 0 of 2 |
| Estonian | 12 | 6 | 11 | 5 | 2 of 5 |

The Estonian form *struktuuris* (“in the structure”) shows why the two denominators differ. Each tokenizer produced three tokens, but the E5 tokenizer gave `▁` the span [0, 1) and `struktuur` the overlapping span [0, 9). I counted three tokens and marked its suffix alignment unavailable. The same overlap pattern made the alignment unavailable for three Finnish forms. Keeping those cases visible avoids treating an ambiguous offset map as evidence of a matching boundary. [Saved *struktuuris* offsets](results.json#L2381-L2470) · [Counts by tokenizer and language](results.json#L31-L96)

Within each lemma and inessive pair, I also counted how often the inessive used more tokens. The E5 tokenizer used more in 13 of 20 Finnish pairs and 7 of 12 Estonian pairs. The FinBERT tokenizer used more in 4 of 20 Finnish pairs and 3 of 12 Estonian pairs. [Counts by tokenizer and language](results.json#L31-L81)

## Related tokenizer evaluations

MorphScore evaluates how well token boundaries align with morphological boundaries across languages. SampoNLP evaluates BPE tokenizers at different vocabulary sizes for Finnish, Estonian, and Hungarian. This study gives a search team a smaller check it can replay on specific tokenizer revisions. It records individual cases where token counts hide a change in segmentation or where the offsets leave the boundary unclassified. [MorphScore on GitHub](https://github.com/catherinearnett/morphscore) · [SampoNLP on GitHub](https://github.com/AragonerUA/SampoNLP) · [SampoNLP evaluation](https://aclanthology.org/2025.iwclul-1.8/)

## How I’d use the check in a release review

I’d replay the pinned baseline in CI and run the same fixture against separately pinned candidate assets. For a candidate tokenizer, I’d report changes in token counts, token labels, offsets, and the number of inputs with usable offsets. I’d inspect count-preserving changes such as *juunis* and offset exceptions such as *struktuuris* before attributing a ranking change to segmentation. For features that depend on spans, I’d verify those spans against the query text users actually see.

The Finnish and Estonian fixtures use different nouns selected for earlier Wikipedia-title retrieval tests. The sample includes examples inspected during feasibility work. These results establish behavior on the saved isolated forms. A separate evaluation would measure relevance and token budgets on representative queries and documents in both languages.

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
