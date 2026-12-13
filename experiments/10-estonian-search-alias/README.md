# Mini-experiment #10 · Can one Estonian search alias pass a release check?

I tested whether adding the alias *vebinar* → *veebiseminar* helps employees find webinar guides. The alias moved two intended guides from third to first in a mock training portal. It also added a registration guide to a spelling lookup whose glossary page stayed first. The candidate failed the check for newly introduced off-intent results. [Saved results and release checks](results.json)

## Why I tested the rule

In Experiment #9, the Estonian spelling *vebinar* (“webinar”) returned zero results. The intended Wikipedia lead used *veebiseminar* and the English spelling *webinar*. I replayed that query as a known case. With the alias, the intended lead was the only result. I used a separate mock portal to see what the same rule would do when several pages shared webinar vocabulary. [Experiment #9](../09-etwiki-wording/README.md#extension-results) · [Known miss replay](known-miss.json)

## What I held fixed

I froze 13 mock Estonian help pages and 10 queries across seven intents. For each intent I recorded a primary target and any other page that would help that user. The fixture has registration, recording, and audio guides, alongside a glossary and two different event archives. I wrote the pages and assigned the task labels before scoring. [Fixture and labels](fixture.json) · [Protocol](PROTOCOL.md)

Both runs indexed each title and body using the same exact-word BM25 ranker. The candidate adds the standard spelling only when the query has the whole token *vebinar* and lacks *veebiseminar*. A page can match either spelling. When both match, the larger term score contributes once. The rule leaves other query terms in place. [Scoring code](run.py)

## Which queries changed

| Estonian query | What the reader wants | Intended page rank | New off-intent results in the first three |
| --- | --- | --- | --- |
| *vebinar registreerimine* | Register for a webinar | 3 → 1 | None |
| *vebinar salvestis* | Watch a webinar recording | 3 → 1 | None |
| *vebinar heli ei tööta* | Fix missing webinar audio | 1 → 1 | None |
| *vebinar kirjapilt* | Check the spelling of *vebinar* | 1 → 1 | Webinar registration guide |
| *Vebinar 2024 arhiiv* | Find the archive of the series titled “Vebinar 2024” | 1 → 1 | None |

All three task queries with *veebiseminar* kept identical results, as did the controls with inflected *vebinaril* (“at a webinar”) and *koolitustõend* (“training certificate”). Every intended page stayed in the first three. No previously relevant result fell out of the first three. [Full before-and-after lists](results.json)

For the spelling lookup, the baseline returned the glossary and a named archive. The alias filled the third slot with the registration guide because that guide contains *veebiseminar*. The target’s rank would have passed a rank-only check. [Spelling lookup evidence](results.json)

## Release decision

I’d hold the unconditional alias. It recovered the known Wikipedia miss and promoted two intended guides, so I’d keep the spelling pair for a narrower rule. I’d test applying it when surrounding words indicate a training task, such as registration or playback. I’d freeze fresh task, spelling, and named-event queries before testing that change and check both target rank and the relevance of any new pages.

The result describes a mocked collection and authored labels. It gives a team a way to reproduce the trade-off before testing with representative portal searches.

## Reproduce the comparison

From the repository root, use Bash and Python 3.12 to reproduce the mock result. [Frozen fixture](fixture.json)

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  study=experiments/10-estonian-search-alias
  run_dir=$(mktemp -d)
  python3.12 -m venv "$run_dir/.venv"
  python="$run_dir/.venv/bin/python"
  "$python" -m pip install -r "$base/requirements.txt"
  PYTHONPATH="$base/work" "$python" -B "$study/run.py" mock \
    "$study/fixture.json" "$run_dir/results.json"
  cmp "$study/results.json" "$run_dir/results.json"
)
```

The known-case check uses the `exp09/extension-corpus.jsonl` file from #9’s replay. It validates the leads against the published #9 fixture before ranking them. Set `run_dir` to the directory printed by that replay. [Experiment #9 replay](../09-etwiki-wording/README.md#reproduce-the-comparison)

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  prior=experiments/05-etwiki-retrieval
  study=experiments/10-estonian-search-alias
  output=$(mktemp -d)
  export MPLCONFIGDIR="$output/mplconfig"
  PYTHONPATH="$base/work:$base/retrieval:$prior" \
    "$run_dir/.venv/bin/python" -B "$study/run.py" known \
    "$run_dir/exp09/extension-corpus.jsonl" "$output/known-miss.json"
  cmp "$study/known-miss.json" "$output/known-miss.json"
)
```

I verified both outputs byte for byte on Apple silicon macOS with Python 3.12.3. The mock run used a fresh virtual environment, and the known-case run reused the verified #9 corpus.
