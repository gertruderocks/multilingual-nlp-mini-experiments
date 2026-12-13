"""Test two ways of handling context words on the frozen Estonian BM25 index."""
from __future__ import annotations

import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path

from compare import expansion_terms
from extract_pilot_prose import folded, tokens
from run_bm25_smoke_test import B, K1, BM25Index, check_scoring
from score import ANALYZER_OPTIONS, ESTNLTK_VERSION, build_indexes, file_hash, normalize_word, read_corpus
from score_retrieval import CUTOFF

METHODS = ("head_expanded", "context_optional", "context_required")
LABELS = ("relevant", "irrelevant", "unclear")


def group_terms(query: str) -> list[tuple[str, ...]]:
    groups = []
    for token in tokens(query):
        token = folded(token)
        groups.append(expansion_terms(token, normalize_word(token)))
    if not groups:
        raise ValueError(f"Query contains no searchable terms: {query!r}")
    return groups


def rank(
    index: BM25Index,
    documents: dict[int, dict],
    query: str,
    target: int | None,
    require_all: bool,
) -> dict:
    groups = group_terms(query)
    terms = {term: index.term_scores(term) for group in groups for term in group}
    group_scores = []
    for group in groups:
        scores: dict[int, float] = {}
        for term in group:
            for page, value in terms[term].items():
                scores[page] = max(scores.get(page, 0.0), value)
        group_scores.append(scores)
    matches = set(group_scores[0])
    for group in group_scores[1:]:
        if require_all:
            matches.intersection_update(group)
        else:
            matches.update(group)
    scores = {page: sum(group.get(page, 0.0) for group in group_scores) for page in matches}
    ordered = sorted(scores, key=lambda page: (-scores[page], page))
    target_score = scores.get(target, 0.0)
    return {
        "groups": [list(group) for group in groups],
        "matching_documents": len(scores),
        "target_rank_best": 1 + sum(value > target_score for value in scores.values()) if target_score else None,
        "target_rank_worst": sum(value >= target_score for value in scores.values()) if target_score else None,
        "top_10": [
            {
                "page_id": page,
                "title": documents[page]["title"],
                "revision_id": documents[page]["revision_id"],
                "score": scores[page],
                "matched_groups": [[term for term in group if page in terms[term]] for group in groups],
            }
            for page in ordered[:CUTOFF]
        ],
    }


def verify_replay(previous: dict, index: BM25Index, documents: dict[int, dict]) -> int:
    checked = 0
    for cohort in previous["cohorts"].values():
        for query in cohort:
            saved = query["expanded"]
            replayed = rank(index, documents, query["word"], query["target_page_id"], require_all=True)
            if replayed["groups"] != [saved["query_terms"]]:
                raise ValueError(f"Expansion terms changed for {query['word']!r}")
            for field in ("matching_documents", "target_rank_best", "target_rank_worst"):
                if replayed[field] != saved[field]:
                    raise ValueError(f"Experiment 06 replay differs for {query['word']!r}: {field}")
            for actual, expected in zip(replayed["top_10"], saved["top_10"], strict=True):
                for field in ("page_id", "revision_id", "score"):
                    if actual[field] != expected[field]:
                        raise ValueError(f"Top-ten replay differs for {query['word']!r}: {field}")
            checked += 1
    return checked


def add_review(rows: list[dict], judgments: list[dict]) -> dict:
    grades = {(row["intent_id"], row["page_id"]): row["label"] for row in judgments}
    if len(grades) != len(judgments) or set(grades.values()) - set(LABELS):
        raise ValueError("Expected one recognized relevance grade per intent and page")
    totals = {method: Counter({label: 0 for label in LABELS}) for method in METHODS}
    used = set()
    for row in rows:
        intent = "year" if row["id"].startswith("year-") else row["id"]
        for method in METHODS:
            if method not in row:
                continue
            result = row[method]
            counts = Counter({label: 0 for label in LABELS})
            for page in result["top_10"]:
                key = (intent, page["page_id"])
                if key not in grades:
                    raise ValueError(f"Missing relevance grade for {key}")
                used.add(key)
                counts[grades[key]] += 1
            result["judged_top_10"] = dict(counts)
            totals[method].update(counts)
    if used != grades.keys():
        raise ValueError("Relevance grades contain pages outside the top-ten pools")
    return {
        "judged_intent_page_pairs": len(used),
        "displayed_positions_across_query_rows": {method: dict(counts) for method, counts in totals.items()},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="Experiment 05's article and query manifest")
    parser.add_argument("corpus", type=Path, help="Experiment 05's extracted article leads as JSONL")
    parser.add_argument("previous", type=Path, help="Experiment 06's saved results")
    parser.add_argument("queries", type=Path, help="This follow-up's frozen authored cases")
    parser.add_argument("relevance", type=Path, help="Saved rank-blind review labels")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("The output file already exists")
    if version("estnltk") != ESTNLTK_VERSION:
        raise ValueError(f"Expected EstNLTK {ESTNLTK_VERSION}")
    check_scoring()
    previous = json.loads(args.previous.read_text(encoding="utf-8"))
    hashes = {
        name: file_hash(getattr(args, name))
        for name in ("fixture", "corpus", "previous", "queries", "relevance")
    }
    if any(previous["input_sha256"][source] != hashes[source] for source in ("fixture", "corpus")):
        raise ValueError("The corpus and article manifest do not match experiment 06")
    if previous["analyzer"] != {"estnltk": ESTNLTK_VERSION, "options": ANALYZER_OPTIONS} or (
        previous["bm25"] != {"k1": K1, "b": B}
    ):
        raise ValueError("The analyzer or BM25 settings changed")
    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    documents = {document["page_id"]: document for document in fixture["documents"]}
    bodies = read_corpus(args.corpus, fixture["documents"])
    index = build_indexes(bodies)[0]["lemmatized_bm25"]
    checked = verify_replay(previous, index, documents)
    cases = json.loads(args.queries.read_text(encoding="utf-8"))["cases"]
    if len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Expected one row per diagnostic case")
    rows = []
    for case in cases:
        target = case["target_page_id"]
        if target is not None and target not in documents:
            raise ValueError(f"Unknown target page for {case['id']}")
        query = case["query"]
        if len(group_terms(query)) != 2:
            raise ValueError(f"Expected two word groups for {case['id']}")
        row = {**case, "target_title": documents[target]["title"] if target is not None else None}
        if "head" in case:
            if folded(tokens(query)[0]) != case["head"]:
                raise ValueError(f"Short query differs from the first word of {case['id']}")
            row["head_expanded"] = rank(index, documents, case["head"], target, require_all=False)
        row["context_optional"] = rank(index, documents, query, target, require_all=False)
        row["context_required"] = rank(index, documents, query, target, require_all=True)
        rows.append(row)
    review = add_review(rows, json.loads(args.relevance.read_text(encoding="utf-8")))
    report = {"input_sha256": hashes, "verified_single_word_replays": checked, "review": review, "cases": rows}
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
