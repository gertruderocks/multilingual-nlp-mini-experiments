<a name="mini-experiment-8-protocol--finnish-and-estonian-tokenization"></a>

# Mini-experiment 08 protocol · Finnish and Estonian tokenization

Can a check that records only token counts miss a change in where a tokenizer splits an inflected word? Test the same inputs with two pinned tokenizers. Use the comparison to decide what a multilingual component check should record when a team changes tokenizer versions or compares models.

## Freeze the inputs

Use the 20 Finnish dictionary-form and singular inessive pairs already frozen in 01 and the 12 Estonian pairs from 05. The **inessive** expresses “in” in these examples. Each pair uses one noun and an attested grammatical form of that noun. The two language sets contain different nouns and were originally selected for retrieval tests. Keep all 32 pairs, including the two examples inspected during the feasibility check. Save source revisions and token locators so a reviewer can trace each form. [Finnish word pairs and attestations](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Estonian pairs and attestations](../05-etwiki-retrieval/fixture.json)

Lowercase both words in each pair, then apply Unicode NFC normalization. Use the actual attested forms with their diacritics. Define the ending start from the written inessive ending, `-ssa` or `-ssä` in Finnish and `-s` in Estonian. The ending start is an index into the exact normalized string supplied to the tokenizer. Freeze the inputs and ending starts before running the full comparison.

## Measure the splits

Reuse the tokenizer from multilingual E5-small and cased FinBERT at the model revisions and file digests used in 04. Give each tokenizer each word in isolation, with special tokens, prompts, and truncation disabled. Save its token labels and character spans, along with the number of tokens. Keep the word as an input to both tokenizers even though FinBERT was trained for Finnish. [Tokenizer pins and earlier setup](../04-fiwiki-tokenization-dense/PROTOCOL.md#tokenization)

- **For the same inflected word across tokenizers.** Among the cases where both tokenizers supply usable spans, count words with equal token counts. Within that group, count words for which the ending begins at a token boundary in one output and inside a token in the other. This is the difference a count-only check would miss on that same input.
- **For each dictionary form and inflected form.** Record whether the inflected word uses more, fewer, or the same number of pieces. For the inflected form, record whether the ending starts at a boundary or inside a token. Mark the relation unavailable for unknown tokens or unusable offsets, including incomplete or overlapping coverage of the input. Report the counts separately for each tokenizer and language.

The 32 pairs are the input cases. Each case is measured with both tokenizers. The experiment measures isolated-word behavior on these samples. A boundary at the ending’s start is an inspectable feature of the split. Judging retrieval, token budgets, or release readiness would require a separate test with representative queries or documents.
