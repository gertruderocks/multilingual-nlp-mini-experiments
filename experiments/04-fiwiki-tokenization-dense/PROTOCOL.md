<a name="mini-experiment-4-protocol"></a>

# Mini-experiment 04 protocol

When a Finnish query uses an inflected form, how often does the same article still reach the first ten results? Compare surface-form BM25, lemmatized BM25, and a multilingual dense retriever on the same designated targets. Surface-form matching uses normalized tokens as written. Lemmatized matching substitutes an eligible lemma (dictionary headword) when the analysis and filter give a single choice. Record the subword segmentation of titles and their inflected forms for both model tokenizers.

## Fixed inputs

Use the 576 article bodies and 20 designated target pages from experiment 01. Reuse its 60 queries and both sets of saved BM25 ranks. Each target has an exact-title query, an attested inessive query, and an edit-matched nonword. Preserve the spelling and capitalization in the fixture. Verify the snapshot, extracted prose, query fixture, corpus manifest, and saved scores before the comparison. Use the original article prose as input to the dense model.

- Snapshot is Finnish Wikipedia 20261201.
- Query fixture SHA-256 is `c0b0239bb426eaf2dc4a7482aa2acb2a035cda4f46afffa0ae683f6a6f7dd211`.
- Corpus manifest SHA-256 is `6017a122de3a77414907bcbbdd25b75f35ce998fa7f09f860bd742c9ae91ebca`.
- Background prose SHA-256 is `3706630f09f604c73fe6fe69fb45337beb91f6666ac0732cd13738613017c697`.
- Saved BM25 scores SHA-256 is `8609dd3f70ed925962daf93b7ec5e100fb5bf99f214e1e3babe8b085ce1ae588`.

## Tokenization

Compare the tokenizer from `intfloat/multilingual-e5-small` at revision `614241f622f53c4eeff9890bdc4f31cfecc418b3` and the cased FinBERT tokenizer from `TurkuNLP/bert-base-finnish-cased-v1` at revision `87b4eaac147499b3e54d2af200244b502501712c`. Tokenize the 20 titles and their 20 inessive forms in isolation. Save the pieces and counts with special tokens and model prompts omitted. Count how often the inflected form has more, fewer, or the same number of pieces as the title. Use the *Ruoka* and *Ruuassa* pair from experiment 01 as the worked example.

## Dense retrieval

Use the pinned `intfloat/multilingual-e5-small` checkpoint in float32 on CPU. Encode the original query with the model’s `query: ` prefix. Split each complete article body into windows of up to 384 body tokens with 64 tokens of overlap. Add the model’s `passage: ` prefix and special tokens to each window. Use batches of up to 16 and masked mean pooling, then normalize each vector to unit length. Rank an article by the highest cosine similarity between the query and any of its windows. No title metadata is added to any passage. [E5 model card](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

Round article scores to six decimal places before ranking. Give a tied target the last position in its tied group, consistent with the original BM25 target metric. For displaying equal-score pages, use ascending page ID. Dense retrieval scores all 576 articles. BM25 leaves a target unranked when it has no positive match.

## Outcomes and scope

Use MRR@10 over the 20 inflected searches as the primary outcome. A target beyond rank 10 or unranked contributes zero. Also report counts at rank 1 and in the first 10, and every designated article’s rank. Report the exact-title and made-up-word groups separately. For each BM25 baseline, count paired increases, ties, and decreases in reciprocal rank at 10.

The fixed inputs let the comparison show how these retrieval setups behave on the same task. The dense model’s windowing and scoring differ from the lexical index. The tokenization checks describe the pieces alone, while the rankings measure the whole retrieval setup. Target ranks measure recovery of a designated article. The made-up words show how the systems behave when the query was constructed without a meaning. The E5 training mixture includes Wikipedia data, so the study does not establish held-out article performance.
