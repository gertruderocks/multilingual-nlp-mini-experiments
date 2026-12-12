# Multilingual NLP mini-experiments

A series of small, reproducible experiments on language-specific behavior in search and NLP. Findings from one study help shape the next.

| Experiment | What it tests |
| --- | --- |
| [01 · Can searching for the dictionary form of a Finnish word find articles that exact-word search misses?](experiments/01-fiwiki-retrieval/README.md) | Compare exact-word and dictionary-form search on 576 Finnish Wikipedia articles. |
| [02 · When a Finnish search word has several possible dictionary forms, can trying them recover the intended article, and how many extra results are off-topic?](experiments/02-fiwiki-query-expansion/README.md) | Keep the article index fixed, add possible dictionary forms to the search, and review the extra results. |

Each writeup links to its code, results, and replay instructions.
