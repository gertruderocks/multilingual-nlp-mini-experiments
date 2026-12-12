#!/bin/sh
set -eu

cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    printf '%s\n' "Set up .venv as described in REPRODUCE.md." >&2
    exit 1
fi

for file in fiwiki-20261201-pages-articles-multistream.xml.bz2 \
            fiwiki-20261201-pages-articles-multistream-index.txt.bz2
do
    if [ ! -f "downloads/fiwiki/20261201/$file" ]; then
        printf '%s\n' "Missing downloads/fiwiki/20261201/$file. See REPRODUCE.md." >&2
        exit 1
    fi
done

export PYTHONPATH="work:retrieval"
shasum -a 256 -c SHA256SUMS

background=work/fiwiki-20261201-bm25-corpus.jsonl
if [ ! -f "$background" ]; then
    background_stage=$(mktemp -d work/.background.XXXXXX)
    trap 'rm -f "$background_stage/background.jsonl" && rmdir "$background_stage"' EXIT
    .venv/bin/python -B work/build_bm25_corpus.py "$background_stage/background.jsonl"
    ln "$background_stage/background.jsonl" "$background" || test -f "$background"
fi

run_dir=$(mktemp -d)
.venv/bin/python -B retrieval/score_retrieval.py "$run_dir/retrieval-results.json"
cmp retrieval/fiwiki-20261201-retrieval-results.json "$run_dir/retrieval-results.json"
printf '%s\n' "Results match the saved run byte for byte." "Replay output: $run_dir/retrieval-results.json"
