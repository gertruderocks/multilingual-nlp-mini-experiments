"""Build the blind review pool and aggregate judged top-five results."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import random

METHODS = ("expanded_bm25", "e5")
GROUPS = ("exact", "rephrased", "ambiguous", "unsupported")
CUTOFF = 5


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def keyed(rows: list[dict], key: str) -> dict:
    items = {row[key]: row for row in rows}
    if len(items) != len(rows):
        raise ValueError(f"Duplicate {key}")
    return items


def blind_pool(queries: dict, rankings: dict, corpus: dict) -> list[dict]:
    reviewed = []
    for query_id, query in queries.items():
        # Only these fields are shown to the independent relevance assessors.
        documents = set(query["source_hints"])
        documents.update(
            hit["doc_id"] for arm in rankings[query_id]["ranks"].values() for hit in arm
        )
        missing = documents - corpus.keys()
        if missing:
            raise ValueError(f"Unknown article in review pool for {query_id}: {sorted(missing)}")
        shuffled = sorted(documents)
        random.Random(f"fi-help-review-1:{query_id}").shuffle(shuffled)
        reviewed.append({
            "query_id": query_id,
            "query": query["query"],
            "intent": query["intent"],
            "articles": [
                {key: corpus[doc_id][key] for key in ("id", "title", "text")}
                for doc_id in shuffled
            ],
        })
    return reviewed


def dcg(grades: list[int]) -> float:
    return sum((2**grade - 1) / math.log2(rank + 1) for rank, grade in enumerate(grades, 1))


def query_results(rankings: dict, labels: dict, *, answerable: bool) -> dict:
    for method, hits in rankings.items():
        ids = [hit["doc_id"] for hit in hits]
        if len(ids) != len(set(ids)) or len(hits) > CUTOFF or not set(ids) <= labels.keys():
            raise ValueError(f"Incomplete or invalid {method} judgments")
    ideal = dcg(sorted(labels.values(), reverse=True)[:CUTOFF]) if answerable else 0
    scored = {}
    for method in METHODS:
        grades = [labels[hit["doc_id"]] for hit in rankings[method]]
        scored[method] = {
            "grades": grades,
            "ndcg_at_5": round(dcg(grades) / ideal, 8) if ideal else None,
            "first_actionable_rank": next((i for i, grade in enumerate(grades, 1) if grade == 2), None),
        }
    return scored


def summarize_answerable(rows: list[dict]) -> dict:
    if not rows:
        return {"queries": 0}
    summary = {"queries": len(rows)}
    for method in METHODS:
        scores = [row["methods"][method] for row in rows]
        summary[method] = {
            "mean_ndcg_at_5": round(sum(item["ndcg_at_5"] for item in scores) / len(scores), 6),
            "actionable_at_1": sum(item["first_actionable_rank"] == 1 for item in scores),
            "actionable_at_5": sum(item["first_actionable_rank"] is not None for item in scores),
        }
    deltas = [row["methods"]["e5"]["ndcg_at_5"] - row["methods"]["expanded_bm25"]["ndcg_at_5"] for row in rows]
    summary["paired_ndcg_at_5"] = {
        "e5_higher": sum(delta > 0 for delta in deltas),
        "tie": sum(delta == 0 for delta in deltas),
        "expanded_bm25_higher": sum(delta < 0 for delta in deltas),
    }
    return summary


def evaluate(queries: dict, rankings: dict, assessments: dict, pool: dict, scope: dict) -> dict:
    if queries.keys() != assessments.keys() or queries.keys() != pool.keys():
        raise ValueError("Query, pool, and judgment IDs must match")
    expected_unsupported_ids = {
        query_id for query_id, query in queries.items() if query["group"] == "unsupported"
    }
    if scope.keys() != expected_unsupported_ids:
        raise ValueError("A corpus-scope check is required for each unsupported case")
    rows, checks = [], {}
    for query_id, query in queries.items():
        judges = keyed(assessments[query_id]["labels"], "doc_id")
        if judges.keys() != set(pool[query_id]["doc_ids"]):
            raise ValueError(f"Judgments must cover the entire frozen pool for {query_id}")
        if any(item["grade"] not in (0, 1, 2) or not item["rationale"].strip() for item in judges.values()):
            raise ValueError(f"Invalid relevance label for {query_id}")
        labels = {doc_id: item["grade"] for doc_id, item in judges.items()}
        group = query["group"]
        if group == "unsupported":
            if 2 in labels.values() or scope[query_id]["actionable_in_corpus"] is not False:
                raise ValueError(f"Reconcile unexpected supporting evidence for {query_id}")
            checks[query_id] = scope[query_id]["rationale"]
        actionable = 2 in labels.values()
        rows.append({
            "query_id": query_id,
            "group": group,
            "actionable_in_pool": actionable,
            "methods": query_results(rankings[query_id]["ranks"], labels, answerable=actionable),
        })
    answerable = [row for row in rows if row["group"] != "unsupported" and row["actionable_in_pool"]]
    unsupported = [row for row in rows if row["group"] == "unsupported"]
    return {
        "answerable": summarize_answerable(answerable),
        "answerable_by_group": {
            group: {
                "authored_queries": sum(query["group"] == group for query in queries.values()),
                **summarize_answerable([row for row in answerable if row["group"] == group]),
            }
            for group in GROUPS[:-1]
        },
        "unconfirmed_answerable_ids": [
            row["query_id"] for row in rows if row["group"] != "unsupported" and not row["actionable_in_pool"]
        ],
        "unsupported": {
            "queries": len(unsupported),
            **{
                method: {
                    "any_results": sum(bool(row["methods"][method]["grades"]) for row in unsupported),
                    "grade_0_first": sum(row["methods"][method]["grades"][:1] == [0] for row in unsupported),
                    "grade_1_first": sum(row["methods"][method]["grades"][:1] == [1] for row in unsupported),
                }
                for method in METHODS
            },
            "corpus_checks": checks,
        },
        "queries": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", type=Path, required=True)
    parser.add_argument("--rankings", type=Path, required=True)
    actions = parser.add_subparsers(dest="action", required=True)
    pool = actions.add_parser("pool")
    pool.add_argument("--corpus", type=Path, required=True)
    pool.add_argument("--packet", type=Path, required=True)
    pool.add_argument("--manifest", type=Path, required=True)
    score = actions.add_parser("score")
    score.add_argument("--manifest", type=Path, required=True)
    score.add_argument("--judgments", type=Path, required=True)
    score.add_argument("--scope", type=Path, required=True)
    score.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    queries = keyed(read(args.queries), "id")
    rankings = keyed(read(args.rankings), "query_id")
    if queries.keys() != rankings.keys() or any(set(row["ranks"]) != set(METHODS) for row in rankings.values()):
        raise ValueError("Each query must have rankings for both systems")
    if len(queries) != 24 or any(sum(row["group"] == group for row in queries.values()) != 6 for group in GROUPS):
        raise ValueError("Expected six queries per group")
    if args.action == "pool":
        packets = blind_pool(queries, rankings, keyed(read(args.corpus), "id"))
        write(args.packet, packets)
        write(args.manifest, [
            {"query_id": item["query_id"], "doc_ids": [article["id"] for article in item["articles"]]}
            for item in packets
        ])
    else:
        results = evaluate(
            queries, rankings, keyed(read(args.judgments), "query_id"),
            keyed(read(args.manifest), "query_id"), keyed(read(args.scope), "query_id"),
        )
        results["sha256"] = {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in {
                "queries": args.queries, "rankings": args.rankings, "judgments": args.judgments,
                "assessment_pool": args.manifest, "scope": args.scope,
            }.items()
        }
        write(args.output, results)


if __name__ == "__main__":
    main()
