<a name="mini-experiment-10--release-review-of-an-estonian-search-alias"></a>

# When better search rankings aren’t enough

**Should a training portal expand a search for “webinar”?**  
Meghan MacKrell · Search evaluation · Experiment 10

[Illustrated case study (PDF, 3 pages)](Meghan-MacKrell-Estonian-Search.pdf) · [Original technical study](SEARCH-STUDY.md) · [Test protocol](PROTOCOL.md)

An attendee wants to watch a webinar again. In my mock Estonian training portal, the first search result explains how to publish or delete the recording. Those instructions are for the organizer. The attendee’s guide ranks third.

I tested a rule that added the portal’s preferred term, *veebiseminar*, to searches containing *vebinar*. Both words mean “webinar.” The change moved the attendee’s guide from third place to first. The same rule moved the registration guide from third to first in a search for sign-up instructions. The intended page ranked first in **10 of 10 searches, compared with 8 of 10 before**.

**I’d test a narrower rule before release.** For spelling and event-title searches, I’d ruled out adding any unrelated page to the top three. A registration guide appeared third in a spelling search. Whether that would slow a reader down is still an open question.

## Two words for “webinar”

The portal uses *veebiseminar* for “webinar.” An attendee might type *vebinar* instead. I tested a one-way rule. If a query included the whole word *vebinar* but omitted *veebiseminar*, the portal added *veebiseminar* and kept the original words.

[Estonian Language Institute examples](https://teatmik.eki.ee/teatmik/sulandsonad/) · [Portal glossary](fixture.json#L39-L43)

<a name="mock-portal-results"></a>

## An attendee wants to replay a recording

The query was `vebinar salvestis` (“webinar recording”). For this test, I assumed the reader was an attendee. An organizer could have typed the same words. The tables below use short English descriptions of the Estonian pages.

| Rank | Original search | With the new rule |
| --- | --- | --- |
| 1 | Publish or delete a recording | **Watch the recording and find the slides** |
| 2 | Vebinar 2024 event archive | Publish or delete a recording |
| 3 | **Watch the recording and find the slides** | Vebinar 2024 event archive |

Both guides matched *salvestis* (“recording”). The attendee guide also matched the added word *veebiseminar*. That extra match changed the order of the same three pages. The search still had no way to tell who was asking.

[Recording results](results.json#L154-L218) · [Attendee task](fixture.json#L83-L93)

<a name="the-result-that-blocked-release"></a>
<a name="why-the-rule-failed-the-release-check"></a>

## A writer checks the spelling

For `vebinar kirjapilt` (“spelling of vebinar”), the writer needs the portal’s preferred term. Only the glossary answers that question.

| Rank | Original search | With the new rule |
| --- | --- | --- |
| 1 | Spelling glossary | Spelling glossary |
| 2 | Vebinar 2024 event archive | Vebinar 2024 event archive |
| 3 | No third result | **Webinar registration guide** |

The archive was already there. The registration guide appeared only because it matched *veebiseminar*. The glossary stayed first, and the new result displaced nothing. A score based on the position of the glossary alone would miss this change.

[Spelling results](results.json#L431-L491) · [Spelling task](fixture.json#L107-L116)

## Test design

I wrote 13 pages for a fictional portal and tested ten queries covering seven tasks. Before comparing the two versions, I identified the intended page and any other acceptable pages for each task. I kept the pages and keyword ranking method the same in both runs.

| Check set before testing | Result |
| --- | --- |
| Keep the intended page in the top three for registration, playback and audio searches using *vebinar*. | **Pass.** All three stayed in the top three. |
| Preserve every intended page already in the top three. | **Pass.** All ten searches kept their intended page in the top three. |
| Leave searches using the preferred term and searches outside the rule’s scope unchanged. | **Pass.** All five were unchanged. |
| Add no unrelated page to the top three for spelling or event-title searches. | **Fail.** The spelling search gained one. The event-title search kept the same top three. |

[Pages, queries and labels](fixture.json) · [Saved checks](results.json#L10-L15) · [All rankings](results.json)

## Release decision

For a precise lookup, I’d rather leave a slot empty than suggest a different task. Rejecting the rule outright, though, would give up the gains for registration and playback.

I’d compare the original search, the broad rule and a rule limited to registration and playback. One test would use the fictional title *Vebinar 2027 | Ettevõtte registreerimine*. The topic is registering a company. Would the rule mistake that for a request to sign up?

I’d ask independent reviewers to rate the results for new queries. Then I’d watch readers try each version. I’d record which guide they open first, whether they complete the task and how much time they spend looking for instructions.

**I’d reconsider the limit on unrelated results** if the broader rule helped attendees without slowing writers down or leading them to the wrong page.

<a name="replay-of-the-original-wikipedia-miss"></a>
<a name="reproduce-the-comparison"></a>
<a name="mock-portal"></a>
<a name="optional-wikipedia-replay"></a>

## Research and reproducibility

The [original study](SEARCH-STUDY.md) includes the ranking method, a [separate Wikipedia test](SEARCH-STUDY.md#replay-of-the-original-wikipedia-miss) and [instructions for repeating both comparisons](SEARCH-STUDY.md#reproduce-the-comparison). The results above cover only the mock training portal.

[Scoring code](run.py) · [Next study on Russian keyboard input](../11-ru-calc-keyboard-repair/README.md) · [All experiments](../../README.md)
