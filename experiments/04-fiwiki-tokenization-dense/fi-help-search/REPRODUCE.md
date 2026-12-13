<a name="replay-the-finnish-help-search-comparison"></a>

# Replay study 04.1 · Finnish help search

The published inputs are 24 authored tasks in [queries.json](queries.json) and a manifest of 40 help pages in [corpus-manifest.json](corpus-manifest.json). The article text comes from Finnish LibreOffice Calc 26.2 Help, credited to the LibreOffice Documentation Team and published by The Document Foundation under MPL-2.0. The build checks the exact HTML SHA-256 of each page. Retain the downloaded HTML for replay if the versioned site changes. [Calc help guide](https://help.libreoffice.org/26.2/fi/text/scalc/guide/main.html) · [Help license notice](https://help.libreoffice.org/26.2/fi/text/scalc/main0000.html) · [MPL-2.0](https://www.mozilla.org/en-US/MPL/2.0/)

The reference run used Python 3.12.3 on macOS on Apple silicon. Set up the pinned model and environment from [experiment 04](../README.md#reproduce-the-comparison). This follow-up needs the packages and verified model assets from those instructions. It uses its own corpus.

Run from the repository root. The output of the pool step includes the extracted source article text and is intended for local judging. The committed assessment pool records the ordered IDs.

```sh
set -e
base=experiments/04-fiwiki-tokenization-dense
study="$base/fi-help-search"
python="$base/.venv/bin/python"
run_dir=$(mktemp -d)

"$python" -B "$study/build_corpus.py" "$study/corpus-manifest.json" \
  "$run_dir/corpus.json" --html-dir "$run_dir/html"

TOKENIZERS_PARALLELISM=false "$python" -B "$study/retrieve.py" \
  --corpus "$run_dir/corpus.json" --queries "$study/queries.json" \
  --assets "$base/downloads/models" --rankings "$run_dir/rankings.json" \
  --timings "$run_dir/timings.json"

"$python" -B "$study/evaluate.py" \
  --queries "$study/queries.json" --rankings "$run_dir/rankings.json" pool \
  --corpus "$run_dir/corpus.json" --packet "$run_dir/blind-review.json" \
  --manifest "$run_dir/assessment-pool.json"

"$python" -B "$study/evaluate.py" \
  --queries "$study/queries.json" --rankings "$run_dir/rankings.json" score \
  --manifest "$run_dir/assessment-pool.json" --judgments "$study/judgments.json" \
  --scope "$study/scope.json" --output "$run_dir/results.json"

cmp "$study/assessment-pool.json" "$run_dir/assessment-pool.json"
cmp "$study/results.json" "$run_dir/results.json"
```

The comparison uses the saved judgments. Across hardware and library versions, scores can vary and change rankings near a tie. Timing always varies. The timing record lists package versions and hardware architecture. It reports warm single-query latency from 288 calls per method in each of two conditions. In the first condition, the script clears the Python analyzer cache or E5 tokenizer cache before each timed call. After that run, it warms the caches on the same 24 queries and repeats the comparison with those caches retained. It recomputes every ranking in both conditions. Methods alternate. Index construction includes text processing and the in-memory search data structure, and E5 import and model load are timed separately.

Index payload sizes are estimates of the raw data required by these implementations. The BM25 encoding uses compact UTF-8 JSON with the document IDs, document lengths, and postings. The E5 encoding uses a float32 vector matrix plus compact JSON for the shape, document IDs, and passage-to-document mapping. Neither estimate includes dependencies, the source documents, the model file, or process memory overhead. [Timing record](timings.json)
