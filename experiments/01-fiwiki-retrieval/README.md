<a name="mini-experiment-1--exact-word-and-dictionary-form-search-in-finnish"></a>
<a name="mini-experiment-01--exact-word-and-dictionary-form-search-in-finnish"></a>
<a name="mini-experiment-01--surface-form-and-lemmatized-bm25-in-finnish"></a>

# When improving Finnish search makes some results worse

**Meghan MacKrell** · Technical writing and search evaluation · December 2026

I built a search experiment in Python using a local copy of 576 Finnish Wikipedia articles. Could readers find an article by typing the form of a word they’d use in a sentence?

For each of 20 article titles, I chose an *inflected form*, a version of the word with a different grammatical ending. I deliberately chose word forms that were absent from their respective target articles. Searching for each word as typed could still return other articles. **Matching words by their dictionary forms put 12 of the 20 articles in the top ten.** But when I searched for the exact titles, three articles slipped down the list.

## Two searches for the same article

The Finnish word *lehti* can mean “newspaper” or “leaf.” In a sentence, *lehdessä* can mean “in the newspaper.” I tried both forms to find the article *Lehti*.

![For lehdessä, the article Lehti went from unranked to third. For the exact title lehti, it fell from first to third.](lehti-search-ranks.svg)

The original search for *lehdessä* returned four other articles. Matching by dictionary form brought *Lehti* into third place. For *lehti*, the same change pushed it from first to third. A check that counted only top-ten results would have caught the gain and missed the drop. [Compare the two searches](retrieval/fiwiki-20261201-retrieval-results.json#L1888-L1939)

## Why a first-place result can still be wrong

After the change, the assigned article ranked first for 11 of the 20 inflected searches. One of those perfect scores went to a page about a unit of length.

I took *sylissä* from the phrase *kädet sylissä* (“hands in her lap”) and searched for that word alone. The target article, *Syli*, describes a fathom. The search earned full credit for finding the assigned page even though it explained the wrong meaning for that sentence.

[Finnish source sentence](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-train.conllu#L77279-L77286) · [Test word](fiwiki-20261201-independent-triplets.json#L523-L538) · [Article on the unit of length](https://fi.wikipedia.org/w/index.php?oldid=24329662) · [Recorded score](retrieval/fiwiki-20261201-retrieval-results.json#L754-L777)

<a name="use-the-findings-in-a-release-review"></a>

## What I’d check before changing documentation search

Suppose a technician searches for setup instructions. The first guide has the right product name, but it covers an earlier model.

Before recommending a change to a Finnish help center, I’d run three checks.

1. **Record the task.** Ask the technician to describe the setup task in Finnish and identify the model. Confirm the current guide with the engineer responsible for it.
2. **Test both word forms.** Pick a term from the guide’s title. Search for it as written in the title and as the technician used it in a sentence. Compare the first result for each search before and after the change.
3. **Check the instructions.** Ask the technician to open the first result and point out where it confirms the model and revision. Investigate any search that sends them to a different procedure.

I’d hold the change for review if a search that previously led to the correct instructions started pointing to an obsolete version.

[See all 60 searches](QUERY-RESULTS.md) · [Review the method](#design) · [Reproduce the run](#reproduce-the-scored-run)

---

## What I built

I assembled the article collection and wrote the ranking and word-matching rules in Python. I chose all 60 one-word searches before running either version. Each result records the search term, the assigned article’s rank and how the software interpreted the word.

I used the same keyword ranking method, **BM25**, in both runs. The first version matched each word as written (its **surface form**). The second used **lemmatization** to match a word to its dictionary form, or **lemma**, when the possible readings agreed. I applied the same rule to the search terms and the article text.

| Evidence | Project file |
| --- | --- |
| Ranking and scoring | [Python scorer](retrieval/score_retrieval.py) |
| Test searches | [Fixed set of test searches](fiwiki-20261201-independent-triplets.json) |
| Corpus and ranking settings | [Corpus manifest](retrieval/fiwiki-20261201-retrieval-corpus.json) |
| Per-query ranks and aggregate scores | [Saved results](retrieval/fiwiki-20261201-retrieval-results.json) |

The repository contains the code, article list, test searches, and saved results. The article text comes from a snapshot of Finnish Wikipedia published by Wikimedia. [Download and replay instructions](REPRODUCE.md)

```mermaid
flowchart TD
    dump["Finnish Wikipedia snapshot and file index"] --> articles["Extract 576 article bodies"]
    articles --> inputs["Use the same inputs in both runs"]
    queries["60 saved one-word searches"] --> inputs
    inputs --> exact["Index and search original word forms"]
    inputs --> lemma["Index and search lemma-normalized tokens"]
    exact --> rawRank["Rank articles with BM25"]
    lemma --> lemmaRank["Rank articles with BM25"]
    rawRank --> results["Compare target ranks and scores"]
    lemmaRank --> results
```

## Why start with Finnish?

I chose Finnish because I’ve studied and used it for years, so I can inspect the examples myself. Finnish and Estonian are both Finnic languages in the Uralic family. That makes Estonian a related language for testing how well the evaluation transfers. [The Oxford Guide to the Uralic Languages](https://academic.oup.com/book/43672/chapter-abstract/366303229)

Finnish changes word forms to express relationships such as location. *Ruoka* becomes *ruuassa* by adding the case ending *-ssa* (“in” here) to the stem *ruua-*. Surface-form BM25 treats *ruoka* and *ruuassa* as separate search terms. [Finnish and Estonian noun morphology](https://doi.org/10.1017/S0332586517000142) · [Prior work on Finnish information retrieval](https://trepo.tuni.fi/bitstream/handle/10024/65988/to_stem_or_lemmatize_2005.pdf)

When search supplies the sources for an assistant, a missed keyword match can remove an article from the material the assistant sees. This test isolates that retrieval step using a fixed collection and known targets.

## Design

I built the collection from the December 1, 2026 Finnish Wikipedia snapshot. I started with the 20 targets and chose three pages linked from each target so related articles could compete for the same searches. One linked page was shared, leaving 59 distinct articles. For background, I reused a reproducible sample of 500 pages drawn in an order determined by hashing their page IDs. Of those, 497 yielded usable article text. I kept those 576 articles fixed so both versions of the search faced the same competition. [Corpus manifest](retrieval/fiwiki-20261201-retrieval-corpus.json) · [Background sampling record](fiwiki-20261201-expanded-screen.json)

The three searches for each article served different purposes.

- **Exact title.** The title appears in the target article’s indexed text. This checks whether the change affects searches that already have an exact match.
- **Attested inflected form.** All 20 forms are recorded in the source sentences and use the Finnish singular **inessive**, the grammatical case that expresses “in” in *ruuassa*. I selected them because those exact forms were absent from the corresponding indexed articles.
- **Edit-matched nonword.** Starting from the normalized title, I made up a string with the same number, types, and positions of character edits as the paired inflected search. I checked that it was absent from the target’s indexed text. This controls for the spelling change when testing whether matches come from grammatical forms.

I took the recorded forms from Finnish-FTB, a **treebank** (a collection of grammatically annotated sentences), and used Voikko to screen the made-up words. Both versions use the same saved set of test searches. [Finnish-FTB attestation source](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

## How the ranking works

**BM25** is a keyword-scoring method. It gives rarer terms more weight, gives diminishing credit for repeated matches, and adjusts for article length. I kept its settings fixed across both versions so I could test the effect of changing how words match. [BM25 on the BEIR retrieval benchmark](https://arxiv.org/abs/2104.08663)

Both configurations split the queries and articles into searchable units called **tokens**. They apply Unicode NFC normalization to standardize equivalent character sequences and **case folding** to ignore capitalization. They use the same BM25 settings (`k1=1.2`, `b=0.75`). [PyOmorfi documentation](https://pypi.org/project/pyomorfi/) · [Universal Dependencies morphology](https://universaldependencies.org/u/overview/morphology.html)

- **Surface-form BM25** uses the normalized surface form in both the query and the article index. The saved results call this configuration `raw_bm25`.
- **Lemmatized BM25** also runs the Finnish word analyzer PyOmorfi on the query and article tokens. It uses a lemma when every eligible reading supplies the same single alphabetic lemma. Otherwise it retains the casefolded surface form.

## How I measured results

**Mean reciprocal rank at 10 (MRR@10)** gives more credit when the assigned article ranks higher. A target ranked first earns 1, a target ranked third earns 1/3, and any target that misses the top ten earns zero. I used the last position in any tie and averaged the scores across queries. MRR@10 for the 20 inflected searches was my primary measure.

## Results

| Query condition | Surface-form BM25 MRR@10 | Lemmatized BM25 MRR@10 | Targets in top 10, surface form → lemmatized |
| --- | ---: | ---: | ---: |
| Exact title | 0.867 | 0.838 | 20 → 20 |
| Attested inflected form | 0.000 | 0.567 | 0 → 12 |
| Edit-matched nonword | 0.000 | 0.000 | 0 → 0 |

[See all 20 inflected searches and their target ranks](QUERY-RESULTS.md).

**Missing pages.** The first run missed all 20 assigned articles for inflected searches. Eight searches returned nothing. The other 12 returned different articles. In the second run, eight targets remained unranked. In those cases, the analyzer proposed competing lemmas or supplied more than one lemma for a single reading, so the rule kept the normalized word as written. [Per-query results](retrieval/fiwiki-20261201-retrieval-results.json)

**Why *Lehti* slipped.** The word `lehti` occurred once in the *Lehti* article in both runs. Matching by dictionary form increased the number of articles competing for that term from nine to 28. All three articles that slipped in exact-title searches listed multiple meanings. *Hulluus* (“madness”) moved from second to first as *Lehti* fell from first to third. Both runs had 15 first-place results for exact titles, even as the mean reciprocal rank fell from 0.867 to 0.838. [Matching counts](retrieval/fiwiki-20261201-retrieval-results.json#L1888-L1915) · [Exact-title totals](retrieval/fiwiki-20261201-retrieval-results.json#L52-L75)

### How the other searches behaved

**A search that went from no results to a first-place match.** Searching for *ruuassa* (“in the food”) returned no articles in the first run. Matching it to *ruoka* (“food”) put the [assigned article](https://fi.wikipedia.org/w/index.php?oldid=24389903) first among 14 results.

![Surface-form BM25 for ruuassa returned no pages. Lemmatized BM25 searched for ruoka, returned 14 pages, and ranked the assigned article Ruoka first.](ruuassa-search-results.svg)

**Two checks on the same article.** Both runs ranked *Ruoka* first when I searched for its exact title. Neither returned a result for *Reuehpa*, a made-up word. It takes four letter edits to get from *Ruoka* to *Reuehpa*, the same number it takes to get to *Ruuassa*.

**A word with two readings.** For *liikkeessä* (“in motion”), the Finnish morphological analyzer PyOmorfi proposed two interpretations. One treated it as a form of the noun *liike* (“movement”). The other treated *liikkeessä* as an adverb with its own lemma. Because the lemmas differed, my rule kept the word as typed. Both searches returned three articles and missed *Liike*. [Saved ranks for Liikkeessä](retrieval/fiwiki-20261201-retrieval-results.json#L422-L445)

### What the results can tell us

The scores describe 20 selected titles and one Finnish grammatical case. Seven of the targets were disambiguation pages that list several meanings. The experiment measured where a preselected article ranked. To assess how often readers find what they need, I’d test a broader set of Finnish searches, record the intended meaning of each and ask readers to judge the results.

## Reproduce the scored run

Follow the [setup instructions](REPRODUCE.md) to install the pinned Python dependencies and obtain the exact December 1, 2026 Finnish Wikipedia dump and index. Then run this command from the experiment directory.

```sh
./reproduce.sh
```

The script rebuilds the background corpus from the saved article list if needed, verifies the input fingerprints, scores all 60 queries, and compares the resulting JSON with the [saved result](retrieval/fiwiki-20261201-retrieval-results.json).

On macOS with Apple silicon and Python 3.12.3, the pinned dependencies and checksum-verified dump reproduced the saved results byte for byte, including a rebuild of all 497 background article bodies. [Verification details](REPRODUCE.md#3-replay-the-scored-run)

[Original research write-up](https://github.com/gertruderocks/multilingual-nlp-mini-experiments/blob/a320127e2dfcf33fb14edec47f4c70331aeb16fb/experiments/01-fiwiki-retrieval/README.md) · [Scoring code](retrieval/score_retrieval.py) · [Input and result checksums](SHA256SUMS)

<a name="next-experiments"></a>

## Related research

- **02 · Query expansion.** I revisited the eight missed searches by changing only the queries and keeping the same lemmatized index. Adding `liike` alongside `liikkeessä`, for example, moved *Liike* from unranked to fifth. I also checked what else the expanded searches returned. [Experiment 02](../02-fiwiki-query-expansion/README.md) · [Saved rank for Liikkeessä](../02-fiwiki-query-expansion/results.json#L5157-L5165)
- **03 · Finnish morphological analyzers.** I compared which candidate lemmas my search code kept from Voikko and Omorfi on 60 new Finnish words. [Experiment 03](../03-finnish-analyzers/README.md)
- **04 · Tokenization and retrieval.** I checked how two tokenizers split the title and search forms and compared an embedding-based search with the two original keyword runs on the same articles. [Experiment 04](../04-fiwiki-tokenization-dense/README.md)
- **05 · Surface-form and lemmatized search in Estonian.** I built test cases and controls from Estonian sources to see which search failures recurred. [Experiment 05](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)

<a name="about-this-work"></a>

## About the author

[Meghan MacKrell](https://github.com/gertruderocks) is a content designer and technical writer with a background in information science, multilingual content and technical communication. Her independent research explores how language and search technology affect people’s ability to find and use information.

[Read the bilingual LibreOffice Calc guide](../04-fiwiki-tokenization-dense/fi-help-search/README.md) · [Browse the research series](../../README.md)
