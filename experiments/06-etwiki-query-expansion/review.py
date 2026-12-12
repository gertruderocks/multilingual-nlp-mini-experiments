"""Pool the first ten results by query and summarize saved relevance judgments."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import file_digest
import json
from pathlib import Path

REVIEW_COHORTS = ("original_miss", "fresh_ambiguous")
LABELS = ("relevant", "irrelevant", "unclear")


def top_ids(row: dict, method: str) -> set[int]:
    return {page["page_id"] for page in row[method]["top_10"]}


def packet(report: dict, corpus: Path) -> dict:
    with corpus.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != report["input_sha256"]["corpus"]:
            raise ValueError("Review corpus differs from the one used for scoring")
    with corpus.open(encoding="utf-8") as stream:
        articles = {row["page_id"]: row for row in map(json.loads, stream)}
    return {"queries": [
        {
            "word": query["word"],
            "target_title": query["target_title"],
            "target_prose": articles[query["target_page_id"]]["prose"],
            "results": [articles[page_id] for page_id in sorted(
                top_ids(query, "baseline") | top_ids(query, "expanded")
            )],
        }
        for cohort in REVIEW_COHORTS for query in report["cohorts"][cohort]
    ]}


def read_labels(path: Path) -> dict:
    judgments = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["query"], int(row["page_id"])
            if key in judgments or row["label"] not in LABELS or not row["rationale"].strip():
                raise ValueError(f"Duplicate or invalid relevance judgment for {key}")
            judgments[key] = row["label"]
    return judgments


def summarize(report: dict, judgments: dict) -> dict:
    expected, groups = set(), {}
    for cohort in REVIEW_COHORTS:
        totals = {key: Counter() for key in ("baseline", "expanded", "entered", "left")}
        rows = []
        for query in report["cohorts"][cohort]:
            word = query["word"]
            baseline, expanded = (top_ids(query, method) for method in ("baseline", "expanded"))
            keys = {(word, page_id) for page_id in baseline | expanded}
            if missing := keys - judgments.keys():
                raise ValueError(f"Missing relevance judgments: {sorted(missing)}")
            expected.update(keys)
            row = {"query": word}
            for key, pages in (
                ("baseline", baseline), ("expanded", expanded),
                ("entered", expanded - baseline), ("left", baseline - expanded),
            ):
                labels = Counter(judgments[word, page_id] for page_id in pages)
                row[key] = {label: labels[label] for label in LABELS}
                totals[key].update(labels)
            rows.append(row)
        groups[cohort] = {
            "totals": {
                key: {label: counts[label] for label in LABELS} | {"returned": counts.total()}
                for key, counts in totals.items()
            },
            "queries": rows,
        }
    if extra := judgments.keys() - expected:
        raise ValueError(f"Judgments outside the review pool: {sorted(extra)}")
    return groups


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("output", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--corpus", type=Path, help="Build a review packet from these article leads")
    source.add_argument("--labels", type=Path, help="Summarize these completed relevance judgments")
    args = parser.parse_args()
    report = json.loads(args.results.read_text(encoding="utf-8"))
    data = summarize(report, read_labels(args.labels)) if args.labels else packet(report, args.corpus)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
