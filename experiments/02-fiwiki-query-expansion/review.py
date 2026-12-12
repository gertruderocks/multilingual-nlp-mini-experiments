"""Prepare pooled relevance review and score the resulting labels."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path

from compare import write_json
from score_retrieval import CUTOFF, MANIFEST, corpus_documents, read_json

REVIEW_COHORTS = ("original_miss", "fresh_ambiguous")
LABELS = ("relevant", "irrelevant", "unclear")


def result_ids(query: dict, variant: str) -> set[int]:
    return {row["page_id"] for row in query[variant]["top_10"]}


def packet(report: dict) -> dict:
    prose = dict(corpus_documents(read_json(MANIFEST)))
    queries = []
    for cohort in REVIEW_COHORTS:
        for query in report["cohorts"][cohort]:
            pages = {row["page_id"]: row for variant in ("baseline", "expanded")
                     for row in query[variant]["top_10"]}
            queries.append({
                "word": query["word"],
                "intended_title": query["target_title"],
                "intended_revision_id": query["target_revision_id"],
                "results": [
                    {
                        "page_id": page_id, "title": pages[page_id]["title"],
                        "revision_id": pages[page_id]["revision_id"], "prose": prose[page_id],
                    }
                    for page_id in sorted(pages)
                ],
            })
    return {"queries": queries}


def read_labels(path: Path) -> dict:
    labels = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for record in csv.DictReader(stream):
            key = record["query"], int(record["page_id"])
            label = record["label"]
            if key in labels or label not in LABELS or not record["rationale"].strip():
                raise ValueError(f"Duplicate or invalid relevance judgment for {key}")
            labels[key] = label
    return labels


def summarize(report: dict, labels: dict) -> dict:
    expected = set()
    groups = {}
    for cohort in REVIEW_COHORTS:
        rows = []
        totals = {key: Counter() for key in ("baseline", "expanded", "entered", "left")}
        for query in report["cohorts"][cohort]:
            word = query["word"]
            before, after = (result_ids(query, variant) for variant in ("baseline", "expanded"))
            expected.update((word, page_id) for page_id in before | after)
            row = {"query": word}
            for key, pages in (
                ("baseline", before), ("expanded", after), ("entered", after - before),
                ("left", before - after),
            ):
                observed = Counter(labels[(word, page_id)] for page_id in pages)
                row[key] = {label: observed[label] for label in LABELS}
                totals[key].update(observed)
            rows.append(row)

        def counts(key: str) -> dict:
            data = totals[key]
            return {label: data[label] for label in LABELS} | {"returned": data.total()}

        study = {key: counts(key) for key in totals}
        for variant in ("baseline", "expanded"):
            bucket = study[variant]
            bucket["precision_at_10"] = bucket["relevant"] / (CUTOFF * len(rows))
            bucket["relevant_share_of_returned"] = (
                bucket["relevant"] / bucket["returned"] if bucket["returned"] else None
            )
        groups[cohort] = {"totals": study, "queries": rows}
    if labels.keys() != expected:
        raise ValueError(f"Judgments include pages outside the review pool: {labels.keys() - expected}")
    return groups


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--labels", type=Path, help="summarize labels instead of writing review packet")
    args = parser.parse_args()
    report = read_json(args.results)
    data = summarize(report, read_labels(args.labels)) if args.labels else packet(report)
    write_json(args.output, data)


if __name__ == "__main__":
    main()
