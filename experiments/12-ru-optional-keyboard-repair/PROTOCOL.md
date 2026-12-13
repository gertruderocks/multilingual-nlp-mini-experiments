# Study 12 protocol · Optional correction for Russian Calc help

## Question

Can a Russian help search offer an opt-in keyboard correction for useful missing terms while keeping the typed query and its rankings available? Study 11 found two actionable recoveries missed by an empty-results trigger, and its broader rule also silently changed a literal identifier. Study 12 isolates when to offer help and what happens when a reader accepts or dismisses it. [Study 11 and its release decision](../11-ru-calc-keyboard-repair/README.md#release-decision)

## Freeze inputs before the run

Reuse the 40 versioned Russian LibreOffice Calc Help 26.2 pages and the surface-form BM25 ranker from Study 11. Use its same letter-key layout mapping, known protected terms, and top-three display cutoff. Study 11’s cases motivated the new rules and are outside the scored set.

Freeze 24 newly authored queries with AI drafting assistance. For 12 help tasks, identify a source guide and deliberately mistype one Cyrillic token by using its US keyboard keys. Source-guide targets come from the documented task and page IDs, independent of the rankings. Freeze 12 typed-as-intended controls, six literal lookups and six clean or out-of-scope queries. Include deliberately constructed identifier collisions to test what happens when the same string has a plausible Russian mapping. These controls probe specific failure modes and do not estimate their prevalence. [Study queries](queries.json) · [Source manifest](../11-ru-calc-keyboard-repair/corpus-manifest.json)

## Hold the correction method fixed

Use Study 11’s rule to propose a Russian replacement when exactly one distinct unprotected ASCII-letter token has zero literal postings and a positive count after mapping. Replace only raw ASCII spans whose substitution gives the expected normalized tokens. The engine sees the typed query and an explicit literal-mode flag. The fixture’s task descriptions, control groups, corrupted terms and expected guides are scoring inputs only.

| Policy | When to check for a candidate |
| --- | --- |
| Empty results | When literal search returns zero pages. |
| Missing token | Even when other terms return results. |
| Missing token with a code-prefix guard | Apply the missing-token rule unless the first lexical token is *код* (“code”) or *артикул* (“item number”). |

All three policies retain the exact typed input and literal first three results on the initial view and after dismissing a suggestion. Only explicit acceptance runs the proposed query. Apply the same explicit literal mode to every case in a separate check. Literal mode always searches the typed input and suppresses offers.

## Scores and decision

- On the damaged queries, count exact corrected-query offers and compare known-guide ranks in the first three, before and after accepting each available offer. Use the original ranks for cases with no offer. Report paired gains and losses and compare each missing-token policy with the empty-results policy.
- On each unchanged control group, count how many queries receive an offer. An offer on a clean or deliberately literal request is a false offer even if the query and results remain unchanged.
- Check exact query text and complete rank payloads on initial, dismissed, accepted and literal-mode views. Check accepted output against an independent literal call on the offered query. Run the same state checks in CI with a small synthetic corpus.
- Require at least one net gain in known-guide top-three results over the empty-results policy, zero offers on the 12 unchanged controls, and zero navigation-state failures before taking a missing-token policy into a broader trial.

Known-guide ranks say whether the system surfaced the preselected source. Other relevant pages may exist. The run measures which suggestions can be offered and what accepting would retrieve. The fixture and offline interactions do not establish usage, task completion, or production incidence.
