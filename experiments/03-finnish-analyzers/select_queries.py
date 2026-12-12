"""Create the Finnish-FTB comparison fixture without loading either analyzer."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

PROJECT = Path(__file__).resolve().parent
EXPERIMENTS = PROJECT.parent
ORIGINAL = EXPERIMENTS / "01-fiwiki-retrieval" / "fiwiki-20261201-independent-triplets.json"
FOLLOWUP = EXPERIMENTS / "02-fiwiki-query-expansion" / "fresh-queries.json"
REFERENCE_FILENAME = "fi_ftb-ud-test.conllu"
REFERENCE = ORIGINAL.parent / "downloads" / "reference-ftb" / REFERENCE_FILENAME
REFERENCE_COMMIT = "0eb47468cf2a4eb37c6f7ff35ec28cc525e82746"
REFERENCE_SHA256 = "f7b738e86bf79c4c2db18ad8141649b175846d9f57c452ac1ca8671cc34f954e"
CASES = ("Gen", "Par", "Ine", "Ill")
PER_CASE = 15
SEED = "fiwiki-exp03"


def folded(word: str) -> str:
    return unicodedata.normalize("NFC", word).casefold()


def file_hash(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, content: dict) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(content, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def prior_words() -> set[str]:
    words = {"talo", "talossa"}
    for item in read_json(ORIGINAL)["items"]:
        words.add(folded(item["title"]))
        for query in item["queries"].values():
            words.add(folded(query["word"]))
            if "lemma" in query:
                words.add(folded(query["lemma"]))
    for item in read_json(FOLLOWUP)["items"]:
        words.update((folded(item["word"]), folded(item["query_evidence"]["lemma"])))
    return words


def read_candidates(reference: Path, excluded: set[str]) -> dict[tuple[str, str, str], dict]:
    if file_hash(reference) != REFERENCE_SHA256:
        raise ValueError("The Finnish-FTB test file does not match the recorded checksum")
    candidates = {}
    sentence_id = None
    with reference.open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith("# sent_id = "):
                sentence_id = line.removeprefix("# sent_id = ").strip()
            if not line.strip():
                sentence_id = None
                continue
            if line.startswith("#"):
                continue
            fields = line.rstrip("\n").split("\t")
            if len(fields) != 10 or not sentence_id:
                raise ValueError("Unexpected CoNLL-U row or missing sentence ID")
            token, word, lemma, upos, _, features, *_ = fields
            if not token.isdigit() or upos != "NOUN":
                continue
            form, base = folded(word), folded(lemma)
            attrs = dict(feature.split("=", 1) for feature in features.split("|") if "=" in feature)
            case = attrs.get("Case")
            if attrs.get("Number") != "Sing" or case not in CASES:
                continue
            if not (form.isalpha() and base.isalpha()) or form == base:
                continue
            if form in excluded or base in excluded:
                continue
            candidates.setdefault((form, base, case), {
                "word": word, "lemma": lemma, "case": case,
                "sentence_id": sentence_id, "token_id": int(token),
            })
    return candidates


def selection_key(key: tuple[str, str, str]) -> tuple[bytes, tuple[str, str, str]]:
    form, lemma, case = key
    return sha256(f"{SEED}:{case}:{form}:{lemma}".encode("utf-8")).digest(), key


def select(reference: Path) -> dict:
    candidates = read_candidates(reference, prior_words())
    available = Counter(key[2] for key in candidates)
    counts = Counter()
    forms, lemmas, items = set(), set(), []
    for form, lemma, case in sorted(candidates, key=selection_key):
        if counts[case] < PER_CASE and form not in forms and lemma not in lemmas:
            items.append(candidates[(form, lemma, case)])
            forms.add(form)
            lemmas.add(lemma)
            counts[case] += 1
    if any(counts[case] != PER_CASE for case in CASES):
        raise ValueError(f"At least one case fell short of the fixed quota: {counts}")
    return {
        "reference": {
            "name": "UD Finnish-FTB",
            "file": REFERENCE_FILENAME,
            "commit": REFERENCE_COMMIT,
            "sha256": REFERENCE_SHA256,
        },
        "prior_fixture_sha256": {
            path.name if path == ORIGINAL else "experiment-02/fresh-queries.json": file_hash(path)
            for path in (ORIGINAL, FOLLOWUP)
        },
        "selection_seed": SEED,
        "eligible_word_lemma_pairs_by_case": {case: available[case] for case in CASES},
        "selected_by_case": {case: counts[case] for case in CASES},
        "items": items,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    write_json(args.output, select(args.reference))


if __name__ == "__main__":
    main()
