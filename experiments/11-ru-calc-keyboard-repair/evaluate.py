"""Evaluate Russian keyboard-repair rankings against a frozen, blind review pool."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

LITERAL = "literal"
ZERO = "repair_on_zero"
PARTIAL = "repair_on_missing_token"
REFERENCE = "clean_reference"
POLICIES = (LITERAL, ZERO, PARTIAL)
DAMAGED_GROUPS = ("mixed_layout", "cyrillic_layout")
CONTROL_GROUPS = ("clean_control", "unsupported_control")
CUTOFF = 3


def keyed(rows: list[dict], key: str) -> dict:
    indexed = {row[key]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"Duplicate {key}")
    return indexed


def fold(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def score_case(case_id: str, row: dict, pool: dict, assessment: dict) -> dict:
    group = row["group"]
    if group not in (*DAMAGED_GROUPS, *CONTROL_GROUPS):
        raise ValueError(f"Unknown case group for {case_id}: {group}")
    damaged = group in DAMAGED_GROUPS
    expected_arms = {*POLICIES, REFERENCE} if damaged else set(POLICIES)
    corruption = row["corruption"]
    if row["arms"].keys() != expected_arms or (corruption is not None) != damaged:
        raise ValueError(f"Unexpected arms or corruption for {case_id}")

    doc_ids = pool["doc_ids"]
    assessments = keyed(assessment["labels"], "doc_id")
    if len(doc_ids) != len(set(doc_ids)) or set(doc_ids) != assessments.keys():
        raise ValueError(f"Judgments must cover exactly the frozen pool for {case_id}")
    for item in assessments.values():
        if type(item["grade"]) is not int or item["grade"] not in (0, 1, 2) or not item["rationale"].strip():
            raise ValueError(f"Invalid judgment for {case_id}/{item['doc_id']}")
    grades = {doc_id: item["grade"] for doc_id, item in assessments.items()}

    literal = {hit["doc_id"] for hit in row["arms"][LITERAL]["top_3"]}
    scored = {}
    for method, arm in row["arms"].items():
        ranked = [hit["doc_id"] for hit in arm["top_3"]]
        match_count = arm["match_count"]
        if (
            type(match_count) is not int or match_count < 0
            or len(ranked) != min(CUTOFF, match_count)
            or len(ranked) != len(set(ranked))
            or not set(ranked) <= grades.keys()
        ):
            raise ValueError(f"Invalid or unjudged top three for {case_id}/{method}")
        rewritten = arm["rewritten_token"]
        can_rewrite = method == PARTIAL or (method == ZERO and row["arms"][LITERAL]["match_count"] == 0)
        if rewritten is not None and not can_rewrite:
            raise ValueError(f"Unexpected rewrite for {case_id}/{method}")
        false_rewrite = rewritten is not None and (
            not damaged
            or fold(rewritten["original"]) != fold(corruption["typed"])
            or fold(rewritten["repair"]) != fold(corruption["original"])
        )
        scored[method] = {
            "match_count": match_count,
            "rewritten_token": rewritten,
            "false_rewrite": false_rewrite,
            "top_3": [{"doc_id": doc_id, "grade": grades[doc_id]} for doc_id in ranked],
            "first_actionable_rank": next(
                (rank for rank, doc_id in enumerate(ranked, 1) if grades[doc_id] == 2), None
            ),
        }
        if method in POLICIES:
            scored[method]["new_off_intent_doc_ids"] = [
                doc_id for doc_id in ranked if doc_id not in literal and grades[doc_id] == 0
            ]
            scored[method]["displaced_actionable_doc_ids"] = sorted(
                doc_id for doc_id in literal - set(ranked) if grades[doc_id] == 2
            )
    return {
        "case_id": case_id,
        "group": group,
        "query": row["query"],
        "search_query": row["search_query"],
        "corruption": corruption,
        "actionable_in_pool": 2 in grades.values(),
        "arms": scored,
    }


def effects(rows: list[dict]) -> dict:
    report = {}
    for method in POLICIES:
        scores = [row["arms"][method] for row in rows]
        report[method] = {
            "rewrites": sum(item["rewritten_token"] is not None for item in scores),
            "false_rewrites": sum(item["false_rewrite"] for item in scores),
            "cases_with_new_off_intent": sum(bool(item["new_off_intent_doc_ids"]) for item in scores),
            "new_off_intent_appearances": sum(len(item["new_off_intent_doc_ids"]) for item in scores),
            "cases_with_displaced_actionable": sum(bool(item["displaced_actionable_doc_ids"]) for item in scores),
            "displaced_actionable_appearances": sum(len(item["displaced_actionable_doc_ids"]) for item in scores),
        }
    return {"cases": len(rows), "arms": report}


def hit(row: dict, method: str, cutoff: int) -> bool:
    rank = row["arms"][method]["first_actionable_rank"]
    return rank is not None and rank <= cutoff


def paired(rows: list[dict], baseline: str, cutoff: int) -> dict:
    deltas = [int(hit(row, PARTIAL, cutoff)) - int(hit(row, baseline, cutoff)) for row in rows]
    return {
        "gains": deltas.count(1),
        "ties": deltas.count(0),
        "losses": deltas.count(-1),
        "net_gains": sum(deltas),
    }


def summarize_damage(rows: list[dict]) -> dict:
    answered = [row for row in rows if row["actionable_in_pool"]]
    return {
        "cases": len(rows),
        "answered_in_pool": len(answered),
        "unconfirmed_ids": [row["case_id"] for row in rows if not row["actionable_in_pool"]],
        "actionability": {
            method: {
                "actionable_at_1": sum(hit(row, method, 1) for row in answered),
                "actionable_at_3": sum(hit(row, method, 3) for row in answered),
            }
            for method in (*POLICIES, REFERENCE)
        },
        "paired": {
            baseline: {
                "actionable_at_1": paired(answered, baseline, 1),
                "actionable_at_3": paired(answered, baseline, 3),
            }
            for baseline in (LITERAL, ZERO)
        },
        "effects": effects(rows),
    }


def evaluate(rankings: dict, pool_rows: list[dict], judgment_rows: list[dict]) -> dict:
    ranked = keyed(rankings["rows"], "case_id")
    pool = keyed(pool_rows, "case_id")
    judgments = keyed(judgment_rows, "case_id")
    if not ranked or not (ranked.keys() == pool.keys() == judgments.keys()):
        raise ValueError("Rankings, assessment pool, and judgments must have the same case IDs")
    cases = [score_case(case_id, row, pool[case_id], judgments[case_id]) for case_id, row in ranked.items()]
    damaged = [row for row in cases if row["group"] in DAMAGED_GROUPS]
    controls = [row for row in cases if row["group"] in CONTROL_GROUPS]
    empty = [row for row in damaged if row["arms"][LITERAL]["match_count"] == 0]
    nonempty = [row for row in damaged if row["arms"][LITERAL]["match_count"] > 0]
    nonempty_report = summarize_damage(nonempty)
    control_report = effects(controls)
    paired_over_zero = nonempty_report["paired"][ZERO]["actionable_at_3"]
    control_risk = control_report["arms"][PARTIAL]
    checks = {
        "at_least_one_paired_gain_in_nonempty_answered_cases": paired_over_zero["gains"] >= 1,
        "at_least_one_net_gain_in_nonempty_answered_cases": paired_over_zero["net_gains"] >= 1,
        "zero_rewrites_on_unchanged_controls": control_risk["rewrites"] == 0,
        "zero_new_off_intent_on_unchanged_controls": control_risk["new_off_intent_appearances"] == 0,
    }
    return {
        "judged_pairs": sum(len(row["doc_ids"]) for row in pool.values()),
        "damaged_cases": {
            "all": summarize_damage(damaged),
            "literal_empty": summarize_damage(empty),
            "literal_nonempty": nonempty_report,
            "by_group": {
                group: summarize_damage([row for row in damaged if row["group"] == group])
                for group in DAMAGED_GROUPS
            },
        },
        "unchanged_controls": {
            "all": control_report,
            "by_group": {
                group: effects([row for row in controls if row["group"] == group])
                for group in CONTROL_GROUPS
            },
        },
        "all_case_effects": effects(cases),
        "guardrail": {"passed": all(checks.values()), "checks": checks},
        "cases": cases,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("rankings", "pool", "judgments", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    inputs = {name: getattr(args, name).read_bytes() for name in ("rankings", "pool", "judgments")}
    result = evaluate(
        json.loads(inputs["rankings"]),
        json.loads(inputs["pool"]),
        json.loads(inputs["judgments"]),
    )
    result["input_sha256"] = {name: sha256(data).hexdigest() for name, data in inputs.items()}
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
