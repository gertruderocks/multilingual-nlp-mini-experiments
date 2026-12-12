"""Compare two query rules on experiment 05's fixed Estonian BM25 index.

Add experiment 05 and experiment 01's work and retrieval directories to PYTHONPATH.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from fractions import Fraction
from importlib.metadata import version
import json
from pathlib import Path

from extract_pilot_prose import folded
from run_bm25_smoke_test import B, K1, BM25Index, check_scoring
from score import (
    ANALYZER_OPTIONS,
    ESTNLTK_VERSION,
    build_indexes,
    evaluate,
    file_hash,
    normalize_word,
    read_corpus,
    validate_targets,
)
from score_retrieval import CUTOFF, reciprocal


def expansion_terms(surface: str, analysis: dict) -> tuple[str, ...]:
    lemmas = {lemma for lemma in analysis["candidate_lemmas"] if lemma.isalpha()}
    return (surface, *sorted(lemmas - {surface}))


def rank(index: BM25Index, terms: tuple[str, ...], target: int, documents: dict[int, dict]) -> dict:
    scores = {}
    matches = defaultdict(list)
    for term in terms:
        for page_id, score in index.term_scores(term).items():
            scores[page_id] = max(scores.get(page_id, 0.0), score)
            matches[page_id].append(term)
    ordered = sorted(scores, key=lambda page_id: (-scores[page_id], page_id))
    target_score = scores.get(target, 0.0)
    best_rank, worst_rank = None, None
    if target_score:
        best_rank = 1 + sum(score > target_score for score in scores.values())
        worst_rank = sum(score >= target_score for score in scores.values())
    return {
        "query_terms": list(terms),
        "matching_documents": len(scores),
        "target_score": target_score,
        "target_rank_best": best_rank,
        "target_rank_worst": worst_rank,
        "top_10": [
            {
                "page_id": page_id,
                "title": documents[page_id]["title"],
                "revision_id": documents[page_id]["revision_id"],
                "score": scores[page_id],
                "matched_terms": matches[page_id],
            }
            for page_id in ordered[:CUTOFF]
        ],
    }


def compare_query(index: BM25Index, documents: dict[int, dict], page_id: int, word: str) -> dict:
    surface = folded(word)
    analysis = normalize_word(surface)
    baseline = rank(index, (analysis["term"],), page_id, documents)
    expanded = rank(index, expansion_terms(surface, analysis), page_id, documents)
    baseline_ids = {page["page_id"] for page in baseline["top_10"]}
    expanded_ids = {page["page_id"] for page in expanded["top_10"]}
    return {
        "word": word,
        "target_page_id": page_id,
        "target_title": documents[page_id]["title"],
        "target_revision_id": documents[page_id]["revision_id"],
        "normalization": analysis,
        "baseline": baseline,
        "expanded": expanded,
        "entered_top_10": sorted(expanded_ids - baseline_ids),
        "left_top_10": sorted(baseline_ids - expanded_ids),
    }


def summarize(rows: list[dict]) -> dict:
    summary = {"queries": len(rows)}
    for method in ("baseline", "expanded"):
        ranks = [row[method]["target_rank_worst"] for row in rows]
        values = list(map(reciprocal, ranks))
        summary[method] = {
            "hits_at_10": sum(value > 0 for value in values),
            "mrr_at_10": float(sum(values, Fraction()) / len(rows)),
            "ranked": sum(rank is not None for rank in ranks),
        }
    return summary


def check_fresh(items: list[dict], original_words: set[str], documents: dict, bodies: dict) -> None:
    fresh_words, fresh_ids = set(), set()
    for item in items:
        page_id = item["page_id"]
        document = documents.get(page_id)
        if document is None or any(item[key] != document[key] for key in ("title", "revision_id")):
            raise ValueError(f"Fresh query target differs from the article manifest: {page_id}")
        word, title = folded(item["word"]), folded(item["title"])
        if word in original_words or word in fresh_words or page_id in fresh_ids:
            raise ValueError(f"Repeated fresh query or target: {word} ({page_id})")
        if not word.isalpha() or not title.isalpha() or title not in bodies[page_id] or word in bodies[page_id]:
            raise ValueError(f"Fresh query fails the target lead token checks: {word} ({page_id})")
        candidates = normalize_word(word)["candidate_lemmas"]
        if title not in candidates or sum(lemma.isalpha() for lemma in candidates) < 2:
            raise ValueError(f"Fresh query has no usable ambiguous analysis for its target: {word} ({page_id})")
        fresh_words.add(word)
        fresh_ids.add(page_id)


def compare(fixture: dict, corpus: Path, previous: dict, fresh: dict) -> dict:
    check_scoring()
    bodies = read_corpus(corpus, fixture["documents"])
    documents = {document["page_id"]: document for document in fixture["documents"]}
    targets = fixture["targets"]
    validate_targets(targets, documents, bodies)
    indexes, counts = build_indexes(bodies)
    replay = evaluate(targets, documents, indexes)
    if replay != previous["results"]:
        raise ValueError("Experiment 05's original queries did not replay exactly")
    corpus_metadata = {
        "pages": len(bodies),
        "token_instances": counts.total(),
        "token_normalization": dict(sorted(counts.items())),
    }
    if corpus_metadata != previous["corpus"]:
        raise ValueError("Experiment 05's corpus token normalization changed")

    original_words = {folded(query["word"]) for row in replay for query in row["queries"].values()}
    check_fresh(fresh["items"], original_words, documents, bodies)
    index = indexes["lemmatized_bm25"]
    cohorts = defaultdict(list)
    for row in replay:
        page_id = row["page_id"]
        for condition, query in row["queries"].items():
            word = query["word"]
            result = compare_query(index, documents, page_id, word)
            saved = query["lemmatized_bm25"]
            baseline = result["baseline"]
            for key in ("matching_documents", "target_score", "target_rank_best", "target_rank_worst"):
                if baseline[key] != saved[key]:
                    raise ValueError(f"The comparison baseline changed for {word}: {key}")
            if baseline["query_terms"] != [saved["query_token"]]:
                raise ValueError(f"The comparison baseline query term changed for {word}")
            cohort = condition
            if condition == "estonian_inflection" and saved["target_rank_worst"] is None:
                cohort = "original_miss"
            cohorts[cohort].append(result)
    if [folded(row["word"]) for row in cohorts["original_miss"]] != ["lörtsis"]:
        raise ValueError("Expected lörtsis to be the sole unranked inflection in experiment 05")
    for item in fresh["items"]:
        cohorts["fresh_ambiguous"].append(compare_query(index, documents, item["page_id"], item["word"]))

    return {
        "analyzer": {"estnltk": ESTNLTK_VERSION, "options": ANALYZER_OPTIONS},
        "bm25": {"k1": K1, "b": B},
        "corpus": corpus_metadata,
        "top_k": CUTOFF,
        "baseline_queries_verified": sum(len(row["queries"]) for row in replay),
        "summary": {name: summarize(rows) for name, rows in cohorts.items()},
        "cohorts": dict(cohorts),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="Experiment 05's article and query manifest")
    parser.add_argument("corpus", type=Path, help="Experiment 05's extracted article leads as JSONL")
    parser.add_argument("previous", type=Path, help="Experiment 05's saved results")
    parser.add_argument("fresh", type=Path, help="Frozen fresh query fixture")
    parser.add_argument("output", type=Path, help="Path for the new JSON results")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("the output file already exists")
    if version("estnltk") != ESTNLTK_VERSION:
        raise ValueError(f"Expected EstNLTK {ESTNLTK_VERSION}")
    previous = json.loads(args.previous.read_text(encoding="utf-8"))
    input_hashes = {name: file_hash(getattr(args, name)) for name in ("fixture", "corpus")}
    if input_hashes != previous["input_sha256"]:
        raise ValueError("Experiment 05's fixture or corpus differs from the saved inputs")
    if previous["analyzer"] != {"estnltk": ESTNLTK_VERSION, "options": ANALYZER_OPTIONS} or (
        previous["bm25"] != {"k1": K1, "b": B}
    ):
        raise ValueError("Experiment 05's analyzer or BM25 settings changed")
    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    fresh = json.loads(args.fresh.read_text(encoding="utf-8"))
    results = compare(fixture, args.corpus, previous, fresh)
    report = {
        "input_sha256": {**input_hashes, "previous": file_hash(args.previous), "fresh": file_hash(args.fresh)},
        **results,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(results["summary"], indent=2))


if __name__ == "__main__":
    main()
