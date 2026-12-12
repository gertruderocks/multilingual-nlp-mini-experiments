"""Find fresh ambiguous searches in the UD test split and the #5 collection."""
from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path

from build_inputs import write_json
from prepare_candidates import REFERENCE_SHA256, folded, verify_file
from score import ESTNLTK_VERSION, normalize_word, read_corpus

SEED = "etwiki-exp06"


def attestations(path: Path, titles: set[str]) -> dict:
    found = defaultdict(list)
    sentence_id = None
    with path.open(encoding="utf-8") as stream:
        for source_line, line in enumerate(stream, 1):
            if line.startswith("# sent_id = "):
                sentence_id = line.removeprefix("# sent_id = ").strip()
            if line.startswith("#") or not line.strip():
                continue
            token, form, lemma, upos, _, feats, *_ = line.rstrip("\n").split("\t")
            word, base = folded(form), folded(lemma)
            features = dict(feat.split("=", 1) for feat in feats.split("|") if "=" in feat)
            case = features.get("Case")
            if (
                token.isdigit() and upos == "NOUN" and base in titles and word.isalpha()
                and word != base and features.get("Number") == "Sing" and case not in {None, "Nom"}
            ):
                found[base, word].append({
                    "sentence_id": sentence_id, "token_id": int(token),
                    "source_line": source_line, "case": case,
                })
    return found


def eligible_queries(fixture: dict, bodies: dict, reference: Path) -> list[dict]:
    old_ids = {row["page_id"] for row in fixture["targets"]}
    old_terms = {folded(word) for row in fixture["targets"] for word in row["queries"].values()}
    articles = defaultdict(list)
    for document in fixture["documents"]:
        title, page_id = folded(document["title"]), document["page_id"]
        if page_id not in old_ids and title.isalpha() and title in bodies[page_id]:
            articles[title].append(document)

    candidates = []
    for (base, word), evidence in attestations(reference, set(articles)).items():
        if word in old_terms:
            continue
        lemmas = [lemma for lemma in normalize_word(word)["candidate_lemmas"] if lemma.isalpha()]
        if len(lemmas) < 2 or base not in lemmas:
            continue
        for document in articles[base]:
            if word not in bodies[document["page_id"]]:
                candidates.append({
                    **{key: document[key] for key in ("page_id", "title", "revision_id")},
                    "word": word, "lemma": base, "candidate_lemmas": lemmas, "attestations": evidence,
                })
    return sorted(candidates, key=lambda row: sha256(
        f"{SEED}:{row['page_id']}:{row['word']}".encode("utf-8")
    ).digest())


def select(candidates: list[dict], reviews: list[dict]) -> list[dict]:
    decisions = {(row["page_id"], row["word"]): row for row in reviews}
    expected = {(row["page_id"], row["word"]) for row in candidates}
    if decisions.keys() != expected or len(decisions) != len(reviews):
        raise ValueError("Sense reviews must cover every eligible pair exactly once")
    items, pages, words = [], set(), set()
    for candidate in candidates:
        page_id, word = candidate["page_id"], candidate["word"]
        review = decisions[page_id, word]
        evidence = next((item for item in candidate["attestations"]
                         if item["source_line"] == review["source_line"]), None)
        if evidence is None or not review["reason"].strip() or review["decision"] not in {"include", "exclude"}:
            raise ValueError(f"Invalid sense decision for {word} ({page_id})")
        if review["decision"] == "include" and page_id not in pages and word not in words:
            items.append({
                **{key: value for key, value in candidate.items() if key != "attestations"},
                "attestation": evidence, "sense_note": review["reason"],
            })
            pages.add(page_id)
            words.add(word)
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reviews", type=Path, help="Freeze the fresh queries using these sense decisions")
    args = parser.parse_args()
    if version("estnltk") != ESTNLTK_VERSION:
        raise ValueError(f"Expected EstNLTK {ESTNLTK_VERSION}")
    verify_file(args.reference, REFERENCE_SHA256)
    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    bodies = read_corpus(args.corpus, fixture["documents"])
    candidates = eligible_queries(fixture, bodies, args.reference)
    output = {
        "reference": fixture["reference"], "seed": SEED,
        "eligible_pairs": len(candidates),
        "eligible_titles": len({row["page_id"] for row in candidates}),
    }
    if args.reviews:
        output["items"] = select(candidates, json.loads(args.reviews.read_text(encoding="utf-8")))
    else:
        output["candidates"] = candidates
    write_json(args.output, output)


if __name__ == "__main__":
    main()
