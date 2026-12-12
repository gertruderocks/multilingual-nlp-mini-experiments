"""Find attested Estonian 'in' forms whose dictionary forms match snapshot titles."""
from __future__ import annotations

import argparse
import bz2
from collections import Counter, defaultdict
from hashlib import file_digest
import json
from pathlib import Path
import unicodedata

REFERENCE_REVISION = "e0b08dedc5da11339b98768fcd2acc2f7c8cb68e"
REFERENCE_SHA256 = "ad138953e46b36ea378c28b21a70265dba56c6696ec9f7418adae01d5dfb1525"
SNAPSHOT = "20261201"
INDEX_SHA256 = "606210b468f668ab6946e72cf813043c86e4a1fddbf100a66885703815c0dd04"


def folded(word: str) -> str:
    return unicodedata.normalize("NFC", word).casefold()


def verify_file(path: Path, expected_sha256: str) -> None:
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected_sha256:
            raise ValueError(f"{path} does not match the pinned input")


def read_attestations(reference: Path) -> dict:
    pairs = defaultdict(list)
    sentence_id = None
    with reference.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if line.startswith("# sent_id = "):
                sentence_id = line.removeprefix("# sent_id = ").strip()
            if line.startswith("#") or not line.strip():
                continue
            token_id, word, lemma, pos, _, features, *_ = line.rstrip("\n").split("\t")
            if not token_id.isdigit() or pos != "NOUN":
                continue
            if not {"Case=Ine", "Number=Sing"} <= set(features.split("|")):
                continue
            form, base = folded(word), folded(lemma)
            if form == base or not form.isalpha() or not base.isalpha():
                continue
            pairs[base, form].append({
                "sentence_id": sentence_id,
                "token_id": int(token_id),
                "source_line": line_number,
            })
    return pairs


def match_titles(index: Path, lemmas: set[str]) -> dict:
    matches = defaultdict(list)
    with bz2.open(index, "rt", encoding="utf-8") as stream:
        for line in stream:
            offset, page_id, title = line.rstrip("\n").split(":", 2)
            base = folded(title)
            if base in lemmas:
                matches[base].append({
                    "page_id": int(page_id),
                    "title": title,
                    "offset": int(offset),
                })
    return matches


def prepare(reference: Path, index: Path) -> dict:
    verify_file(reference, REFERENCE_SHA256)
    verify_file(index, INDEX_SHA256)
    attestations = read_attestations(reference)
    matches = match_titles(index, {lemma for lemma, _ in attestations})
    candidates = [
        {
            "lemma": lemma,
            "form": form,
            "spelling_change": "adds_s" if form == lemma + "s" else "other_change",
            "attestations": evidence,
            "title_matches": matches[lemma],
        }
        for (lemma, form), evidence in sorted(attestations.items())
        if lemma in matches
    ]
    return {
        "reference": {
            "file": "et_edt-ud-test.conllu",
            "revision": REFERENCE_REVISION,
            "sha256": REFERENCE_SHA256,
        },
        "snapshot": {"date": SNAPSHOT, "index_sha256": INDEX_SHA256},
        "attested_pairs": len(attestations),
        "matched_pairs": len(candidates),
        "matched_lemmas": len(matches),
        "by_spelling_change": dict(Counter(row["spelling_change"] for row in candidates)),
        "candidates": candidates,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Pinned et_edt-ud-test.conllu")
    parser.add_argument("index", type=Path, help="Pinned compressed Estonian Wikipedia index")
    args = parser.parse_args()
    print(json.dumps(prepare(args.reference, args.index), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
