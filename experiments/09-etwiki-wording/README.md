<a name="mini-experiment-9--when-one-word-changes-an-estonian-search-result"></a>

# Mini-experiment 09 · When one word changes an Estonian search result

All three Estonian queries about booking a hotel room on Booking.com ranked the intended article first. Two of the booking verbs matched zero article openings. A check based on target rank would have passed those variants without showing the vocabulary gap. [Saved Booking.com ranks and term matches](results.json#L126-L233)

I built a regression fixture that changes one query token at a time and records what each token actually matches. In ten fresh query pairs, seven alternatives kept the intended article first and three returned no results. The term counts show when the new wording found the article, when unchanged words carried the query, and when the search missed entirely. [Saved results](results.json)

## How I tested wording changes

All queries and articles were in Estonian. I used documented borrowing from English and Russian to find alternative wording for each topic. The source-language labels describe the borrowing step in the cited references and serve as fixture metadata. For each intent, I fixed the target article, surrounding query words, and search settings. I ran a reference query and swapped one token at a time for an alternative that fit the same intent. Reference terms can have their own borrowing histories. [Case selection, glosses, and evidence](selection.json)

I tested three phrasings for each of three pilot intents, then two phrasings for each of ten fresh intents. Each fresh intent supplied a new target and vocabulary check. I froze the queries and intended article revisions before scoring. [Protocol](PROTOCOL.md) · [Frozen fixture](fixture.json)

Both runs used surface-form BM25, a lexical ranking method. I normalized the text to Unicode NFC and applied case folding to the tokens. The scorer sums contributions from distinct matching query terms, so a partial match can rank. Both collections use the same 99 background article openings from the December 1, 2026 snapshot. The pilot adds three target leads for 102 leads. The extension instead adds ten new targets and 16 linked leads for 125 leads. For every query, I recorded target rank, total matching leads, each token’s document frequency (how many leads contain it), and its occurrences in the target lead. [Scoring code](run.py) · [Pyserini lexical retrieval documentation](https://github.com/castorini/pyserini/blob/master/docs/usage-search.md#traditional-lexical-models)

## Pilot results

The results below give target ranks in reference, English-derived, and Russian-derived order. I used the last position for tied scores. An unranked target had no matching query terms in its lead, so other leads could still appear.

| Estonian words tested | Target ranks | English meaning in context | Documented source words |
| --- | --- | --- | --- |
| *jumestus* / *meik* / *grimm* | 1 / unranked / 1 | Actor’s makeup. *Grimm* means stage makeup. | English [*make-up*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=meik) · Russian [*грим*](https://sonaveeb.ee/search/unif/est/eki/grimm/1/est), “stage makeup” |
| *jõuk* / *gäng* / *kamp* | 1 / unranked / 1 | Criminal gang. *Gäng* is informal. | English [*gang*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=g%C3%A4ng) · Russian [*компания*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=kamp), “company or group” |
| *reserveerida* / *bukkida* / *broneerida* | 1 / 1 / 1 | To book a hotel room on Booking.com. *Bukkida* is colloquial. | English *book up* · Russian *бронировать*, “to book or reserve.” [Estonian Language Institute note](https://keeleabi.eki.ee/pdf/ks5_171.pdf) |

- **An unchanged term returned a different page.** *Näitleja meik* (“actor’s makeup”) matched one lead on *näitleja* (“actor”). A separate inspection of the frozen index identified that lead as a biography of actor Kārlis Arnolds Avots. *Meik* was absent from the index and the intended *Grimm* article was unranked. A check for empty results alone would have missed this failure. [Makeup query and term matches](results.json#L26-L45) · [Pinned biography](https://et.wikipedia.org/w/index.php?oldid=7281076)
- **Shared terms kept the target first.** In the booking queries, the intended lead matched *booking* and *saab* (“can”). It also matched *broneerida*, the Russian-derived alternative. The identical target ranks conceal a difference in which words supported them. [Booking.com query terms and matches](results.json#L126-L233)

## Extension results

The reference phrasing put all ten intended pages first. Seven alternate phrasings kept that rank, and three returned zero results. The tables show each full Estonian query pair and its target ranks in reference-to-alternative order. [Saved extension results](results.json)

Fifteen of the 20 extension queries matched just one article opening. Two matched multiple openings, and three matched none. The test mainly shows whether the intended article enters the results.

### Queries with words borrowed from Russian

| Estonian reference → alternative | Target rank | English meaning in context | Documented source |
| --- | --- | --- | --- |
| *vangla* → *türm* | 1 → no results | prison | Russian [*тюрьма*](https://sonaveeb.ee/search/unif/est/eki/t%C3%BCrm/1/est), “prison” |
| *tuletorn* → *majakas* | 1 → 1 | lighthouse | Russian [*маяк*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=majakas), “lighthouse or beacon” |
| *sõjaväe vormiriietus* → *sõjaväe munder* | 1 → 1 | military uniform | Russian [*мундир*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=munder), “uniform” |
| *jäik koolikott* → *jäik ranits* | 1 → 1 | rigid school backpack | Russian [*ранец*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=ranits), “satchel or knapsack” |
| *põõnaga vormimantel* → *põõnaga sinel* | 1 → 1 | uniform greatcoat with a back strap | Russian [*шинель*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=sinel), “greatcoat” |

### Queries with words borrowed from English

| Estonian reference → alternative | Target rank | English meaning in context | Documented source |
| --- | --- | --- | --- |
| *ajaveeb* → *blogi* | 1 → 1 | blog | English [*blog*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=blogi) |
| *saadetud e-kiri* → *saadetud meil* | 1 → 1 | sent email | English [*e-mail*](https://eki.ee/teatmik/tsitaatsonade-kirjutamine/) |
| *sülearvuti* → *läptop* | 1 → no results | laptop | English [*laptop*](https://sonaveeb.ee/search/unif/est/eki/laptop/1/est) |
| *pildipunkt* → *piksel* | 1 → 1 | pixel | English [*pixel*](https://eki.ee/teatmik/sulandsonad/) |
| *veebiseminar* → *vebinar* | 1 → no results | webinar | English [*webinar*](https://eki.ee/teatmik/sulandsonad/) |

The Russian-source alternatives illustrate both coverage outcomes. *Vangla* (“prison”) ranked its target first, while *türm*, from Russian *тюрьма*, matched zero leads. The lighthouse lead contains both *tuletorn* and *majakas*, the form borrowed from Russian *маяк*, so either wording found it. Both military greatcoat queries ranked *Sinel* first, and *põõnaga sinel* matched two leads where *põõnaga vormimantel* matched one. The new term changed which pages appeared even though the target rank held. [Prison and lighthouse term matches](results.json#L408-L471) · [Greatcoat term matches](results.json#L552-L591)

The English-source *vebinar* had the same missing-token pattern as *türm*. Its target lead uses *veebiseminar* and the English spelling *webinar*. The adapted Estonian spelling *vebinar* matched zero indexed leads. [Webinar term matches](results.json#L376-L407) · [Pinned webinar article](https://et.wikipedia.org/w/index.php?oldid=6388153)

## Use the findings in a release review

For a help center or catalog, I’d use this fixture to decide which issue to investigate. A missing token such as *vebinar* is a candidate for a documented alias if the wording fits the intended task. A query like *näitleja meik* needs a target check even though it returned a page. A rank-one result carried by unchanged terms needs a term-coverage check before I count the new wording as supported. [Per-query term and rank evidence](results.json)

I tested that alias in a mock training portal in 10. The follow-up checked the first three results and recorded which pages the alias added. [Release review of an Estonian search alias](../10-estonian-search-alias/README.md)

The Query Variation Generators project tests retrieval pipelines across several kinds of validated query variation. This fixture holds one lexical ranker fixed and logs the individual term matches behind each rank. It gives a team a way to trace one reproducible vocabulary failure before investing in a broader relevance evaluation. [Query Variation Generators on GitHub](https://github.com/Guzpenha/query_variation_generators)

These constructed queries test vocabulary coverage in two fixed Wikipedia collections. The English-source extension cases cover digital vocabulary, and the Russian-source cases include topics such as navigation and uniforms. Estimating any effect of borrowing source would require comparable topics and a broader sample. For a release decision, I’d collect representative product queries and judge the relevance of the returned results, including competing matches.

## Reproduce the comparison

Run this from the repository root with Bash, Python 3.12, and `curl`. The shared setup rebuilds the background leads from the pinned sources, including the approximately 339 MB Wikipedia dump. The two `cmp` checks succeed silently when the new files match the saved files byte for byte. [Shared setup](../05-etwiki-retrieval/prepare_replay.sh)

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  prior=experiments/05-etwiki-retrieval
  pairs=experiments/07-etwiki-illatives
  study=experiments/09-etwiki-wording
  run_dir=$(mktemp -d)
  bash "$prior/prepare_replay.sh" "$run_dir"
  python="$run_dir/.venv/bin/python"
  export MPLCONFIGDIR="$run_dir/mplconfig"
  export PYTHONPATH="$base/work:$base/retrieval:$prior:$pairs"

  "$python" -B "$study/run.py" freeze "$study/selection.json" "$run_dir" "$run_dir/exp09"
  cmp "$study/fixture.json" "$run_dir/exp09/fixture.json"
  "$python" -B "$study/run.py" score "$run_dir" "$run_dir/exp09"
  cmp "$study/results.json" "$run_dir/exp09/results.json"
  printf 'Verified results in %s\n' "$run_dir"
)
```

I verified the replay on Apple silicon macOS with Python 3.12.3. The replay reused checksum-verified Wikipedia downloads and rebuilt both collections, the fixture, and the results byte for byte.
