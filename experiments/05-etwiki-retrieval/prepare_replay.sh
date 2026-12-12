#!/usr/bin/env bash
# Rebuild the pinned 99-article corpus shared by the Estonian retrieval studies.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  printf 'Usage: bash experiments/05-etwiki-retrieval/prepare_replay.sh RUN_DIR\n' >&2
  exit 2
fi

run_dir=$1
base=experiments/01-fiwiki-retrieval
study=experiments/05-etwiki-retrieval
python="$run_dir/.venv/bin/python"
snapshot=https://dumps.wikimedia.org/etwiki/20261201
reference=https://raw.githubusercontent.com/UniversalDependencies/UD_Estonian-EDT/e0b08dedc5da11339b98768fcd2acc2f7c8cb68e

mkdir -p "$run_dir"
if [[ ! -x "$python" ]]; then
  python3.12 -m venv "$run_dir/.venv"
fi
"$python" -m pip install --disable-pip-version-check --quiet --only-binary=:all: -r "$study/requirements.txt"

# Existing downloads go through the same checksum validation in build_inputs.py.
download() {
  local url=$1 output=$2
  if [[ ! -f "$output" ]]; then
    curl -fLSs --retry 3 "$url" -o "$output.part"
    mv "$output.part" "$output"
  fi
}

download "$reference/et_edt-ud-test.conllu" "$run_dir/et_edt-ud-test.conllu"
download "$snapshot/etwiki-20261201-pages-articles-multistream-index.txt.bz2" "$run_dir/etwiki-index.txt.bz2"
download "$snapshot/etwiki-20261201-pages-articles-multistream.xml.bz2" "$run_dir/etwiki.xml.bz2"

PYTHONPATH="$base/work" "$python" -B "$study/build_inputs.py" \
  "$run_dir/et_edt-ud-test.conllu" "$run_dir/etwiki-index.txt.bz2" \
  "$run_dir/etwiki.xml.bz2" "$run_dir/fixture.json" \
  --reviews "$study/sense-reviews.json" --corpus "$run_dir/corpus.jsonl"
cmp "$study/fixture.json" "$run_dir/fixture.json"
