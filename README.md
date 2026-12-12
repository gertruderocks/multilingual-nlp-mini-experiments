# Multilingual NLP mini-experiments

I run small, reproducible experiments on how language affects search and other NLP tasks. The first studies follow a Finnish search problem from matching words to deciding which dictionary forms the search should use.

## How the studies connect

The first study asked whether search can match different forms of the same Finnish word. My rule kept the typed word when the analyzer had several ways to interpret it. The search still missed eight of the pages I wanted. Those misses led to the second study, where I let the search try several candidate forms. The third study looked at which suggestions from two Finnish word analyzers would make it into the search. The fourth compared how tokenizers split the search words and how a dense retriever ranked the same articles.

| Published experiment | What I tested | What I found |
| --- | --- | --- |
| [01 · Exact-word and dictionary-form search in Finnish](experiments/01-fiwiki-retrieval/README.md) | Compare exact-word search with converting both article text and search words to dictionary forms. | Exact-word search missed all 20 intended pages in the main comparison. With dictionary forms, the intended page appeared among the first ten results in 12 of those searches. |
| [02 · Query expansion for ambiguous Finnish words](experiments/02-fiwiki-query-expansion/README.md) | Keep the article index fixed and let one search use the word you type plus possible dictionary forms. | All eight previously missed pages appeared among the first ten results for their searches. The first-pass review also flagged off-topic additions. |
| [03 · Comparing two Finnish word analyzers](experiments/03-finnish-analyzers/README.md) | Give Voikko and Omorfi the same 60 Finnish words and check which dictionary forms pass the search rule. | For 13 words, the rule kept the expected form only from PyOmorfi. PyVoikko had returned it alongside a compound breakdown that the rule skipped. |
| [04 · Finnish tokenization and retrieval](experiments/04-fiwiki-tokenization-dense/README.md) | Compare FinBERT and E5 tokenization, then compare dense E5 retrieval with the original BM25 runs on the same articles and queries. | E5 put the intended page among the first ten results for 19 of 20 inflected searches. Dictionary-form BM25 did so for 12. |

Each write-up includes a worked example and links to the code, saved results, and replay instructions.

## Next studies

5. **Apply the evaluation to Estonian.** Build the test cases from Estonian sources and see which patterns recur.

[Details on the Estonian follow-up](experiments/02-fiwiki-query-expansion/README.md#next-experiments)
