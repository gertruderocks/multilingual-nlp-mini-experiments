# Study 11 protocol · Russian wrong-keyboard repair

## Question

Can a Russian help search recover a mistyped Russian token when the other query words already produce results? Compare two triggers for the same repair on one frozen lexical index. This extends Wikimedia’s Russian keyboard second try from a suggestion setting to a controlled full-text help fixture. [CirrusSearch implementation](https://github.com/wikimedia/mediawiki-extensions-CirrusSearch/blob/6715e24d585e90abc2a95bfd2ea073a40a084c48/includes/SecondTry/SecondTryRussianKeyboard.php) · [Wikimedia deployment write-up](https://diff.wikimedia.org/2026/06/11/do-what-i-mean-second-try-suggestions-for-wrong-keyboard-and-transliterated-search/)

## Freeze the inputs and rule

Use the Russian LibreOffice Calc Help 26.2 versions of the 40 topic IDs in Study 04.1. Index extracted article titles and bodies. Record the source HTML and extracted-text hashes. Retain the complete extracted text, including any English fallback within the Russian pages. Source text is by the LibreOffice Documentation Team, published by The Document Foundation. The guide pages state MPL 2.0 unless otherwise specified. [Source manifest](corpus-manifest.json) · [Russian Calc guide and source notice](https://help.libreoffice.org/26.2/ru/text/scalc/guide/csv_files.html) · [Study 04.1](../04-fiwiki-tokenization-dense/fi-help-search/README.md)

The authored fixture contains 16 support tasks with one designated Russian token, eight on queries with intentional Latin anchors and eight on Cyrillic-only queries. Produce one damaged variant per task by substituting the US QWERTY letters on the same physical keys. For example, `CSV импорт` becomes `CSV bvgjhn`. Select corruptible tokens requiring letter keys only. The study covers the resulting surface-token inputs. It does not model the punctuation keys used for some Russian letters, mobile keyboards, or transliteration.

Keep eight clean control queries and four unsupported-intent controls unchanged. Cases can share topics. One deliberately synthetic control treats `bvgjhn` as a literal identifier in `код bvgjhn`, which has the same token sequence as a possible layout mistake in another context. Its function is to test a known ambiguity, not to estimate how often it occurs. Freeze the queries, per-case intent, candidate article hints, and protected complete tokens before producing ranks. Use the corruption annotations only to generate and later audit cases. [Frozen queries and protected tokens](queries.json)

## Compare search policies

Use the same surface-form BM25 scorer and corpus for all arms. Tokenize after Unicode NFC normalization and apply case folding. Add scores for distinct query terms with positive matches. Rank ties by ascending stable article ID and return up to three results.

| Policy | When it can replace a token |
| --- | --- |
| Literal | Always send the typed tokens. |
| Repair on zero results | Apply the layout repair only if literal search finds zero documents. |
| Repair on missing token | Apply the same repair even if other typed tokens already return documents. |

In both repair arms, a candidate must be an ASCII-letter token, outside the protected list, with zero postings as typed and positive postings after the keyboard mapping. Apply replacement only when exactly one distinct token qualifies. Keep the other terms and rerun the complete query. Rank the original undamaged query separately for each corruption case as a reference. The lookup rule does not see the intended token, candidate source pages, or relevance labels. [Scorer](retrieve.py)

## Review the results

Take the union of the top three article IDs from all policies and the clean reference where available. Include the candidate source hints. Shuffle the articles in a deterministic order for each case. Give independent AI reviewers the intended query, task, and title plus extracted body, with the ranking, policy, typed damage, and scores hidden. Grade complete actionable help 2, partial help 1, and off-intent or unhelpful result 0. Document the evidence for each grade. Empty pools need no article judgments.

Report actionable at rank one and in the first three among damaged cases with at least one grade-2 article in the review pool. Report cases without a grade-2 article separately. Break out paired gains, ties, and losses over literal search and the zero-result trigger. Split this comparison by observed literal-empty and literal-nonempty results. The clean reference shows how the same index ranked the intended input. Record what the policy rewrote, whether each rewrite matches the known synthetic corruption, and any new off-intent or displaced actionable results in the top three. Report errors on unchanged controls separately.

For a broader trial of missing-token repair, require at least one net and one paired actionable-at-three gain over the zero-result trigger among nonempty, answerable damaged cases. Require zero rewrites and zero new grade-0 top-three results on unchanged controls. This is a test of the specified policy on authored cases and deliberate challenges. Production prevalence and a deployment decision would require representative queries and independent human judgments.
