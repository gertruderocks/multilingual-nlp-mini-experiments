# Replay Study 12

Run from the repository root with Python 3.12 and Bash. The full replay fetches the same 40 Russian Calc Help 26.2 pages as Study 11. The builder verifies the source and text hashes. The evaluator separately checks the reconstructed corpus hash against the frozen fixture. [Source manifest](../11-ru-calc-keyboard-repair/corpus-manifest.json) · [LibreOffice help guide and licence notice](https://help.libreoffice.org/26.2/ru/text/scalc/guide/format_value.html)

```sh
base=experiments/01-fiwiki-retrieval
prior=experiments/11-ru-calc-keyboard-repair
study=experiments/12-ru-optional-keyboard-repair
run_dir=$(mktemp -d)
python3.12 -m venv "$run_dir/.venv"
python="$run_dir/.venv/bin/python"
"$python" -m pip install -r "$base/requirements.txt"
export PYTHONPATH="$base/work:$prior"

"$python" -B "$prior/build_corpus.py" "$prior/corpus-manifest.json" \
  "$run_dir/corpus.json" --html-dir "$run_dir/html"
"$python" -B "$study/run.py" --corpus "$run_dir/corpus.json" evaluate \
  --output "$run_dir/results.json"
cmp "$study/results.json" "$run_dir/results.json"
```

The JSON preserves the original query and first three results, each offered correction, and the ranking produced by explicit acceptance. A target rank of `null` means the known guide was absent from the first three or the case had no assigned guide. The replay uses the source-guide labels frozen in [queries.json](queries.json).

## Inspect the interaction

After the replay, leave the suggestion visible beside the original results, then compare explicit acceptance and dismissal for the same query.

```sh
query='добавить hfphzlyjcnm'
"$python" -B "$study/run.py" --corpus "$run_dir/corpus.json" search \
  --policy guarded "$query"
"$python" -B "$study/run.py" --corpus "$run_dir/corpus.json" search \
  --policy guarded --action accept "$query"
"$python" -B "$study/run.py" --corpus "$run_dir/corpus.json" search \
  --policy guarded --action dismiss "$query"
"$python" -B "$study/run.py" --corpus "$run_dir/corpus.json" search \
  --policy guarded --literal-mode 'настройка pflfnm Calc'
```

## Replay the post-run diagnostic

This query begins with a format-code cue and includes a real layout error. The missing-token policy offers *код формата для ведущих нулей*. The guarded policy suppresses the offer. The known guide, `integer_leading_zero`, remains third in the original and corrected rankings. This example sits outside the frozen results.

```sh
query='код ajhvfnf для ведущих нулей'
"$python" -B "$study/run.py" --corpus "$run_dir/corpus.json" search \
  --policy missing_token --action accept "$query"
"$python" -B "$study/run.py" --corpus "$run_dir/corpus.json" search \
  --policy guarded "$query"
```

## Run the offline regression check

With the same environment and pinned dependencies, run the command used in GitHub Actions. These tests use synthetic pages. They do not need the reconstructed corpus, model calls, or relevance labels.

```sh
"$python" -B -m unittest discover -s "$study" -v
```
