# Replay Study 11

Run from the repository root with Python 3.12 and Bash. The article text is from the pinned Russian Calc Help release and is rebuilt locally. The review packet contains scraped article text and stays in the replay directory. The saved [assessment pool](assessment-pool.json) contains only article IDs. [Corpus manifest](corpus-manifest.json) · [Source help guide and licence notice](https://help.libreoffice.org/26.2/ru/text/scalc/guide/csv_files.html)

The scorer imports the tokenizer and BM25 implementation from Study 01. Install the shared requirements for those imports. Study 11 scores surface tokens and makes no morphological analyzer calls.

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  study=experiments/11-ru-calc-keyboard-repair
  run_dir=$(mktemp -d)
  python3.12 -m venv "$run_dir/.venv"
  python="$run_dir/.venv/bin/python"
  "$python" -m pip install -r "$base/requirements.txt"
  export PYTHONPATH="$base/work:$base/retrieval"

  "$python" -B "$study/build_corpus.py" "$study/corpus-manifest.json" \
    "$run_dir/corpus.json" --html-dir "$run_dir/html"
  "$python" -B "$study/retrieve.py" --corpus "$run_dir/corpus.json" \
    --queries "$study/queries.json" --rankings "$run_dir/rankings.json" \
    --pool "$run_dir/assessment-pool.json" --packet "$run_dir/blind-packet.json"
  cmp "$study/rankings.json" "$run_dir/rankings.json"
  cmp "$study/assessment-pool.json" "$run_dir/assessment-pool.json"

  "$python" -B "$study/evaluate.py" --rankings "$run_dir/rankings.json" \
    --pool "$run_dir/assessment-pool.json" --judgments "$study/judgments.json" \
    --output "$run_dir/results.json"
  cmp "$study/results.json" "$run_dir/results.json"
)
```

The article builder verifies source HTML and extracted text against the manifest. Save the hash-verified HTML cache for later replay if the versioned site changes. The evaluation reuses the [AI-assisted judgments](judgments.json) and reproduces scoring without rerunning a language model. Each `cmp` succeeds silently when the replay matches.
