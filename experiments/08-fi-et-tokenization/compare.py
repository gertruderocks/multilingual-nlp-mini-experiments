"""Compare token counts and suffix boundaries on frozen Finnish and Estonian nouns."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = {
    "fi": {
        "path": "experiments/01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json",
        "sha256": "c0b0239bb426eaf2dc4a7482aa2acb2a035cda4f46afffa0ae683f6a6f7dd211",
        "pairs": 20,
    },
    "et": {
        "path": "experiments/05-etwiki-retrieval/fixture.json",
        "sha256": "6a435287094ff84becfb2114c3ec344230cd28ba81c8d91e9892e4509fbe8ec3",
        "pairs": 12,
    },
}
SUFFIXES = {"fi": ("ssa", "ssä"), "et": ("s",)}
SUFFIX_RELATIONS = ("at_boundary", "inside_token", "unavailable")
TOKENIZER_VERSIONS = {"transformers": "4.57.6", "tokenizers": "0.22.2"}


def normalized_word(word: str) -> str:
    return unicodedata.normalize("NFC", word.lower())


def pair(language: str, lemma: str, form: str, attestation: dict) -> dict:
    lemma, form = normalized_word(lemma), normalized_word(form)
    suffix = next((item for item in SUFFIXES[language] if form.endswith(item)), None)
    if not lemma.isalpha() or not form.isalpha() or lemma == form or not suffix or len(form) <= len(suffix):
        raise ValueError(f"Expected a distinct singular inessive pair for {lemma!r}: {form!r}")
    return {
        "language": language, "lemma": lemma, "form": form, "suffix": suffix,
        "suffix_start": len(form) - len(suffix), "attestation": attestation,
    }


def read_source(language: str) -> dict:
    source = FIXTURES[language]
    data = (ROOT / source["path"]).read_bytes()
    if sha256(data).hexdigest() != source["sha256"]:
        raise ValueError(f"The frozen {language} input differs from the pinned source")
    return json.loads(data)


def make_fixture() -> dict:
    fi, et = read_source("fi"), read_source("et")
    pairs = []
    for item in fi["items"]:
        query = item["queries"]["finnish_inflection"]
        evidence = query["reference_evidence"]
        if (evidence["upos"], evidence["features"]) != ("NOUN", "Case=Ine|Number=Sing") or any(
            normalized_word(evidence[key]) != normalized_word(query[value])
            for key, value in (("lemma", "lemma"), ("form", "word"))
        ):
            raise ValueError(f"Finnish source evidence disagrees with its query: {query['word']}")
        pairs.append(pair("fi", evidence["lemma"], evidence["form"], {
            "revision": fi["reference"]["commit"],
            **{key: evidence[key] for key in ("file", "sentence_id", "token_id")},
        }))
    for target in et["targets"]:
        pairs.append(pair("et", target["lemma"], target["queries"]["estonian_inflection"], {
            **{key: et["reference"][key] for key in ("revision", "file")},
            **target["attestation"],
        }))

    counts = Counter(item["language"] for item in pairs)
    if counts != {language: spec["pairs"] for language, spec in FIXTURES.items()} or len({
        (item["language"], item["lemma"]) for item in pairs
    }) != len(pairs):
        raise ValueError("Expected the complete published samples with one pair per lemma and language")
    return {"inputs": FIXTURES, "input_normalization": "lowercase, then Unicode NFC", "pairs": pairs}


def tokenize(tokenizer, word: str) -> list[dict]:
    encoded = tokenizer(
        word, add_special_tokens=False, return_offsets_mapping=True,
        return_attention_mask=False, return_token_type_ids=False,
    )
    ids = encoded["input_ids"]
    labels = tokenizer.convert_ids_to_tokens(ids)
    return [
        {"label": label, "offset": offset, "unknown": token_id == tokenizer.unk_token_id}
        for token_id, label, offset in zip(ids, labels, encoded["offset_mapping"], strict=True)
    ]


def suffix_relation(tokens: list[dict], suffix_start: int, word_length: int) -> str:
    """Classify the suffix start only when the offsets cover the full word unambiguously."""
    previous_end = 0
    starts = set()
    for token in tokens:
        offset = token["offset"]
        if token["unknown"] or not isinstance(offset, (list, tuple)) or len(offset) != 2:
            return "unavailable"
        start, end = offset
        if type(start) is not int or type(end) is not int or start != previous_end or not start < end <= word_length:
            return "unavailable"
        starts.add(start)
        previous_end = end
    if previous_end != word_length or not 0 < suffix_start < word_length:
        return "unavailable"
    return "at_boundary" if suffix_start in starts else "inside_token"


def compare(pairs: list[dict], tokenizers: dict) -> list[dict]:
    results = []
    for item in pairs:
        scores = {}
        for name, tokenizer in tokenizers.items():
            lemma = tokenize(tokenizer, item["lemma"])
            form = tokenize(tokenizer, item["form"])
            scores[name] = {
                "lemma_tokens": lemma, "form_tokens": form,
                "token_count_change": len(form) - len(lemma),
                "suffix_start_relation": suffix_relation(form, item["suffix_start"], len(item["form"])),
            }
        results.append({**item, "tokenizers": scores})
    return results


def summarize(results: list[dict], tokenizer_names: tuple[str, ...]) -> dict:
    by_language, cross_tokenizer = {}, {}
    for language in FIXTURES:
        rows = [row["tokenizers"] for row in results if row["language"] == language]
        by_language[language] = {}
        for name in tokenizer_names:
            scores = [row[name] for row in rows]
            changes = [item["token_count_change"] for item in scores]
            relations = Counter(item["suffix_start_relation"] for item in scores)
            by_language[language][name] = {
                "pairs": len(scores),
                "more_tokens": sum(delta > 0 for delta in changes),
                "same_token_count": changes.count(0),
                "fewer_tokens": sum(delta < 0 for delta in changes),
                "suffix_start_relations": {key: relations[key] for key in SUFFIX_RELATIONS},
            }

        comparable = [row for row in rows if all(
            row[name]["suffix_start_relation"] != "unavailable" for name in tokenizer_names
        )]
        equal_count = [row for row in comparable if len({len(row[name]["form_tokens"]) for name in tokenizer_names}) == 1]
        cross_tokenizer[language] = {
            "pairs": len(rows),
            "comparable_suffix_relations": len(comparable),
            "equal_piece_count_and_comparable_suffix_relations": len(equal_count),
            "equal_piece_count_and_different_suffix_relations": sum(
                len({row[name]["suffix_start_relation"] for name in tokenizer_names}) > 1 for row in equal_count
            ),
        }
    return {"by_language": by_language, "cross_tokenizer": cross_tokenizer}


def score(assets: Path, fixture_path: Path) -> dict:
    data = fixture_path.read_bytes()
    fixture = json.loads(data)
    if fixture != make_fixture():
        raise ValueError("The fixture differs from the complete sample of frozen source pairs")
    runtime = {name: version(name) for name in TOKENIZER_VERSIONS}
    if runtime != TOKENIZER_VERSIONS:
        raise ValueError(f"Expected pinned tokenizer dependencies {TOKENIZER_VERSIONS}, got {runtime}")

    sys.path.insert(0, str(ROOT / "experiments/04-fiwiki-tokenization-dense"))
    from encode import ASSET_HASHES, MODEL_REPOS, MODEL_REVISIONS, MODEL_WEIGHTS, load_tokenizers

    tokenizers = load_tokenizers(assets)
    results = compare(fixture["pairs"], tokenizers)
    return {
        "fixture_sha256": sha256(data).hexdigest(),
        "offsets": "Half-open character positions in the normalized input",
        "tokenizer_packages": runtime,
        "tokenizers": {
            name: {
                "repository": MODEL_REPOS[name], "revision": MODEL_REVISIONS[name],
                "asset_hashes": {key: value for key, value in ASSET_HASHES[name].items() if key != MODEL_WEIGHTS},
            }
            for name in tokenizers
        },
        "summary": summarize(results, tuple(tokenizers)),
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    freeze = subcommands.add_parser("freeze", help="Write the verified source pairs")
    freeze.add_argument("output", type=Path)
    scoring = subcommands.add_parser("score", help="Compare the two pinned local tokenizers")
    scoring.add_argument("--assets", required=True, type=Path)
    scoring.add_argument("--fixture", required=True, type=Path)
    scoring.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("the output file already exists")

    result = make_fixture() if args.command == "freeze" else score(args.assets, args.fixture)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
