# Multilingual NLP mini-experiments

I run small, reproducible experiments on how language affects search and other NLP tasks. The first two use Finnish Wikipedia to follow one problem from an initial test to a more focused comparison.

## How the studies connect

The first study asked whether search can match different forms of the same Finnish word. My rule kept the typed word when the analyzer had several ways to interpret it. The search still missed eight of the pages I wanted. Those misses led to the second study, where I let the search try several candidate forms.

| Published experiment | What I tested | What I found |
| --- | --- | --- |
| [01 · Exact-word and dictionary-form search in Finnish](experiments/01-fiwiki-retrieval/README.md) | Compare exact-word search with converting both article text and search words to dictionary forms. | Exact-word search missed all 20 intended pages in the main comparison. With dictionary forms, the intended page appeared among the first ten results in 12 of those searches. |
| [02 · Query expansion for ambiguous Finnish words](experiments/02-fiwiki-query-expansion/README.md) | Keep the article index fixed and let one search use the word you type plus possible dictionary forms. | All eight previously missed pages appeared among the first ten results for their searches. The first-pass review also flagged off-topic additions. |

Each writeup includes a worked example and links to the code, saved rankings, and replay instructions.

## Next studies

3. **Compare Finnish analyzers.** Check where Voikko and Omorfi agree, offer competing forms, or return no usable reading. Use the eight misses as diagnostic examples and test both analyzers on fresh, independently attested word forms.
4. **Examine tokenization and compare retrieval methods.** Inspect how selected tokenizers split the Finnish queries, then compare a multilingual dense retriever with BM25.
5. **Apply the evaluation to Estonian.** Build the test cases from Estonian sources and see which patterns recur.

[Details on the planned studies](experiments/02-fiwiki-query-expansion/README.md#next-experiments)
