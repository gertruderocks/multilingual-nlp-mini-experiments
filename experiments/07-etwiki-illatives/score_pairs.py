"""Compare paired Estonian illatives using experiment 05's two search methods.

Add experiment 05 and experiment 01's work and retrieval directories to PYTHONPATH.
"""
from __future__ import annotations

import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path

from extract_pilot_prose import folded
from run_bm25_smoke_test import B, K1, BM25Index, check_scoring
from score import (
    ANALYZER_OPTIONS,
    ESTNLTK_VERSION,
    METHODS,
    build_indexes,
    file_hash,
    normalize_word,
    read_corpus,
)
from score_retrieval import CUTOFF, reciprocal

VARIANTS = ("short_illative", "long_illative")
OUTCOMES = (
    "same_rank", "both_unranked", "short_only_ranked", "long_only_ranked",
    "short_ranks_higher", "long_ranks_higher",
)


def validate_pairs(targets: list[dict], documents: dict[int, dict]) -> None:
    if not targets:
        raise ValueError("The query fixture must contain at least one pair")
    lemmas = set()
    for target in targets:
        page_id = target["page_id"]
        document = documents.get(page_id)
        if document is None or target["title"] != document["title"]:
            raise ValueError(f"Query target differs from the document manifest for page {page_id}")
        lemma = folded(target["lemma"])
        if not lemma.isalpha() or lemma in lemmas:
            raise ValueError(f"Expected a unique alphabetic lemma for page {page_id}")
        lemmas.add(lemma)
        queries = target["queries"]
        if set(queries) != set(VARIANTS):
            raise ValueError(f"Expected a short and a long query for page {page_id}")
        short, long = (folded(queries[variant]) for variant in VARIANTS)
        if not short.isalpha() or not long.isalpha() or len(short) >= len(long) or not long.endswith("sse"):
            raise ValueError(f"The paired words are not distinct short and long forms for page {page_id}")


def rank_outcome(short: int | None, long: int | None) -> str:
    if short == long:
        return "both_unranked" if short is None else "same_rank"
    if short is None:
        return "long_only_ranked"
    if long is None:
        return "short_only_ranked"
    return "short_ranks_higher" if short < long else "long_ranks_higher"


def evaluate_pairs(targets: list[dict], documents: dict[int, dict], indexes: dict[str, BM25Index]) -> list[dict]:
    results = []
    for target in targets:
        page_id = target["page_id"]
        queries = {}
        for variant in VARIANTS:
            word = target["queries"][variant]
            surface = folded(word)
            normalization = normalize_word(surface)
            queries[variant] = {
                "word": word,
                "normalization": normalization,
                "uses_intended_lemma": normalization["term"] == folded(target["lemma"]),
                "raw_bm25": indexes["raw_bm25"].run(surface, page_id),
                "lemmatized_bm25": indexes["lemmatized_bm25"].run(normalization["term"], page_id),
            }
        short, long = (queries[variant] for variant in VARIANTS)
        results.append({
            **{key: target[key] for key in ("page_id", "title", "lemma")},
            "revision_id": documents[page_id]["revision_id"],
            "queries": queries,
            "paired": {
                method: {
                    "same_query_term": short[method]["query_token"] == long[method]["query_token"],
                    "rank_outcome": rank_outcome(short[method]["target_rank_worst"], long[method]["target_rank_worst"]),
                }
                for method in METHODS
            },
        })
    return results


def summarize(rows: list[dict]) -> dict:
    by_variant = {}
    for variant in VARIANTS:
        queries = [row["queries"][variant] for row in rows]
        by_variant[variant] = {}
        for method in METHODS:
            ranks = [query[method]["target_rank_worst"] for query in queries]
            by_variant[variant][method] = {
                "hits_at_1": ranks.count(1),
                "hits_at_10": sum(rank is not None and rank <= CUTOFF for rank in ranks),
                "ranked": sum(rank is not None for rank in ranks),
                "mrr_at_10": float(sum(map(reciprocal, ranks)) / len(ranks)),
            }
    paired = {}
    for method in METHODS:
        comparisons = [row["paired"][method] for row in rows]
        outcomes = Counter(result["rank_outcome"] for result in comparisons)
        paired[method] = {
            "identical_query_terms": sum(result["same_query_term"] for result in comparisons),
            **{outcome: outcomes[outcome] for outcome in OUTCOMES},
        }
    return {
        "pairs": len(rows),
        "by_variant": by_variant,
        "normalization": {
            "short_uses_intended_lemma": sum(row["queries"][VARIANTS[0]]["uses_intended_lemma"] for row in rows),
            "long_uses_intended_lemma": sum(row["queries"][VARIANTS[1]]["uses_intended_lemma"] for row in rows),
            "both_use_intended_lemma": sum(
                all(row["queries"][variant]["uses_intended_lemma"] for variant in VARIANTS)
                for row in rows
            ),
        },
        "paired": paired,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if version("estnltk") != ESTNLTK_VERSION:
        raise ValueError(f"Expected EstNLTK {ESTNLTK_VERSION}")
    if args.output.exists():
        parser.error("the output file already exists")
    check_scoring()

    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    bodies = read_corpus(args.corpus, fixture["documents"])
    documents = {document["page_id"]: document for document in fixture["documents"]}
    targets = fixture["targets"]
    validate_pairs(targets, documents)
    indexes, token_counts = build_indexes(bodies)
    results = evaluate_pairs(targets, documents, indexes)
    report = {
        "input_sha256": {"fixture": file_hash(args.fixture), "corpus": file_hash(args.corpus)},
        "analyzer": {"estnltk": ESTNLTK_VERSION, "options": ANALYZER_OPTIONS},
        "bm25": {"k1": K1, "b": B},
        "primary_metric": "paired target rank",
        "top_k": CUTOFF,
        "corpus": {
            "pages": len(bodies),
            "token_instances": token_counts.total(),
            "token_normalization": dict(sorted(token_counts.items())),
        },
        "summary": summarize(results),
        "results": results,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
