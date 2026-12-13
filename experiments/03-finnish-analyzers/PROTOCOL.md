<a name="mini-experiment-3-protocol"></a>

# Mini-experiment 03 protocol

When Voikko and Omorfi analyze the same Finnish surface form, how often do the candidate lemmas (dictionary headwords) that survive the search filters include the lemma annotated in a separate corpus? How often do the retained candidate sets agree?

The eight Finnish searches missed in experiment 01 motivate the comparison. The fresh sample is the scored test. The eight old queries serve as diagnostics and appear separately.

## Data and selection

Use the test split of UD Finnish-FTB at revision `0eb47468cf2a4eb37c6f7ff35ec28cc525e82746`. Verify `fi_ftb-ud-test.conllu` with SHA-256 `f7b738e86bf79c4c2db18ad8141649b175846d9f57c452ac1ca8671cc34f954e`. The annotated lemma belongs to a specific use of the word in a sentence. Give each analyzer the isolated word. Record the sentence and token IDs so the original context is traceable. The corpus supplies independent attestations. This design makes no assumption about what sources contributed to either analyzer.

- Use single alphabetic common nouns annotated as singular genitive, partitive, inessive, or illative. Require an alphabetic lemma and a different surface form after Unicode NFC normalization and case folding.
- Exclude the preceding experiments’ search words and reference lemmas, and the earlier `talossa` / `talo` sanity check. Retain the first attestation of each normalized word–lemma–case combination.
- Sort candidates by SHA-256 of the seed `fiwiki-exp03`, case, normalized form, and normalized lemma. Walk that order once and choose 15 examples per case. Keep each normalized form and lemma unique across all 60 cases. Stop if any case falls short.
- Save the fixed fixture before running either analyzer. Its selection uses corpus annotations, previous query fixtures, and the rule above.

## Analyzer inputs and candidate sets

Pin PyVoikko 0.6 and PyOmorfi 1.0.1 with KFST 4.3.3 and immutables 0.21. Record the SHA-256 of each bundled analyzer model. For both tools, pass the NFC-normalized attested spelling and, if different, its casefolded spelling. Combine the candidates from these inputs, normalize them by NFC and case folding, require an alphabetic whole word, and deduplicate.

Use the experiment 02 whole-word policy. In PyOmorfi, take the single lemma from a recognized reading with no derivation or style tag. In PyVoikko, take `BASEFORM` as a whole-word lemma candidate only when `COMPOUND_PARTS` is empty. Keep the excluded readings in the per-item evidence. This compares the candidate sets after applying the query policy to the outputs of the named Python packages and models.

## Outcomes

1. **Coverage of the attested lemma.** For each word, record whether both analyzers include the attested lemma, only one does, or neither does. Report paired counts overall and by case.
2. **Candidate-set agreement.** Track identical nonempty sets, overlapping sets, disjoint nonempty sets, one empty set, and both sets empty. For each analyzer, count words with zero, one, and multiple usable candidates.
3. **Earlier misses.** Show the candidate sets for all eight diagnostic words. Use the lemma attested in Finnish-FTB, including the common-noun reading of `Teossa`, where the designated Wikipedia page was a software product.

A returned candidate may represent another valid use of the isolated word. Coverage here measures whether the attested lemma is among the choices. Agreement and coverage are separate outcomes.

## How the saved run applied the rules

These implementation notes were added after the run. The counts in `results.json` reflect the forms that passed the rules for each library.

- **PyOmorfi.** The [shared recognition helper](../01-fiwiki-retrieval/work/make_query_triplets.py#L24-L31) first excluded readings with a nonfinite weight or a guess tag. The comparison kept a reading’s single lemma if it was alphabetic after normalization and the reading had no derivation or style tag.
- **PyVoikko.** The comparison skipped an entire entry when `COMPOUND_PARTS` was nonempty, including its separate full-word `BASEFORM`. For entries without parts, it took the alphabetic `BASEFORM` after normalization. [Both rules in the comparison code](compare.py#L53-L85)

The [post-run compound audit](README.md#what-the-compound-audit-found) checks how PyVoikko’s coverage changes if its alphabetic `BASEFORM` is also allowed from entries with parts. The individual parts stay out of the candidate set, and PyOmorfi’s rules stay the same.
