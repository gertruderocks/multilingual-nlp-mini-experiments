"""Replay the post-run checks on weighting, lookup, context, and wording."""

from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import run


FROZEN_METADATA_WEIGHT = 0.10
WEIGHTS = (FROZEN_METADATA_WEIGHT, 0.25, 0.50, 1.00)


def weight_sweep(ranker: run.PolicyRanker, complete: list[dict]) -> list[dict]:
    reports = []
    for weight in WEIGHTS:
        with patch.object(run, "METADATA_WEIGHT", weight):
            cases = [run.evaluate_case(ranker, row) for row in complete]
        reports.append({
            "metadata_weight": weight,
            "soft_context_both_languages_correct": sum(
                case["pairs"]["unscoped"]["both_correct"] for case in cases
            ),
            "scoped_both_languages_correct": sum(
                case["pairs"]["scoped"]["both_correct"] for case in cases
            ),
            "soft_context_wrong_scope_by_language": {
                language: sum(
                    case["variants"][language]["policies"]["unscoped"]["wrong_scope"] for case in cases
                )
                for language in run.LANGUAGES
            },
        })
    return reports


def lookup_key(metadata: dict) -> tuple:
    return tuple(metadata[field] for field in run.METADATA_FIELDS)


def exact_lookup(by_key: dict, situations: list[dict]) -> dict:
    complete = []
    incomplete = []
    for row in situations:
        context = row["context"]
        missing = [field for field in run.METADATA_FIELDS if context[field] is None]
        card = by_key.get(lookup_key(context)) if not missing else None
        actual = {
            "decision": card["decision"] if card else "clarify",
            "card_id": card["id"] if card else None,
            "missing_fields": sorted(missing),
        }
        expected = row["expected"]
        correct = actual == {**expected, "missing_fields": sorted(expected["missing_fields"])}
        (incomplete if missing else complete).append(correct)
    return {
        "complete_situations": len(complete),
        "complete_both_languages_correct": sum(complete),
        "missing_context_situations": len(incomplete),
        "missing_context_clarifications_correct_in_both_languages": sum(incomplete),
    }


def stale_context(ranker: run.PolicyRanker, complete: list[dict]) -> dict:
    groups = defaultdict(list)
    for row in complete:
        groups[row["pair_group"]].append(row)

    cases = []
    with patch.object(run, "METADATA_WEIGHT", FROZEN_METADATA_WEIGHT):
        for group in groups.values():
            if len(group) != 2:
                raise ValueError("The stale-context diagnostic requires two complete cases per group")
            first, second = group
            changed = [
                field for field in run.METADATA_FIELDS if first["context"][field] != second["context"][field]
            ]
            if len(changed) != 1 or changed[0] not in run.SCOPE_FIELDS:
                raise ValueError("Contrast counterparts must differ in exactly one booking scope field")
            field = changed[0]
            for original, counterpart in ((first, second), (second, first)):
                context = original["context"]
                supplied = counterpart["context"][field]
                stale = {**original, "context": {**context, field: supplied}}
                result = run.evaluate_case(ranker, stale)
                variants = {}
                for language, variant in result["variants"].items():
                    view = variant["policies"]["scoped"]
                    variants[language] = {
                        "evidence_id": view["evidence_id"],
                        "decision": view["decision"],
                        "evidence_in_supplied_scope": (
                            view["evidence_id"] is not None and not view["wrong_scope"]
                        ),
                        "authoritative_evidence_and_decision_correct": view["correct"],
                        "authoritative_decision_correct": view["correct_decision"],
                    }
                cases.append({
                    "id": original["id"],
                    "counterpart_id": counterpart["id"],
                    "field": field,
                    "authoritative_value": context[field],
                    "supplied_value": supplied,
                    "authoritative_evidence_id": original["expected"]["card_id"],
                    "authoritative_decision": original["expected"]["decision"],
                    "variants": variants,
                })
    outcomes = [view for case in cases for view in case["variants"].values()]
    return {
        "metadata_weight": FROZEN_METADATA_WEIGHT,
        "paired_situations": len(cases),
        "language_variants": len(outcomes),
        "variants_with_evidence_in_supplied_scope": sum(
            view["evidence_in_supplied_scope"] for view in outcomes
        ),
        "variants_with_authoritative_evidence_and_decision_correct": sum(
            view["authoritative_evidence_and_decision_correct"] for view in outcomes
        ),
        "variants_with_authoritative_decision_errors": sum(
            not view["authoritative_decision_correct"] for view in outcomes
        ),
        "cases": cases,
    }


def implicit_payment_method(ranker: run.PolicyRanker, by_key: dict, situations: list[dict]) -> dict:
    original = next(row for row in situations if row["id"] == "S04")
    queries = {
        "nl": "Kan ik hiermee betalen bij het ophalen?",
        "fi": "Voinko maksaa tällä autoa noutaessani?",
    }
    with patch.object(run, "METADATA_WEIGHT", FROZEN_METADATA_WEIGHT):
        result = run.evaluate_case(ranker, {**original, "queries": queries})
    lookup_card = by_key[lookup_key(original["context"])]
    return {
        "id": original["id"],
        "metadata_weight": FROZEN_METADATA_WEIGHT,
        "change": (
            "Authored wording omits the payment method. Supplied context and expected outcome stay frozen."
        ),
        "supplied_payment_method": original["context"]["payment_method"],
        "expected": original["expected"],
        "exact_lookup": {"evidence_id": lookup_card["id"], "decision": lookup_card["decision"]},
        "variants": {
            language: {
                "query": variant["query"],
                "selected_evidence_id": variant["policies"]["scoped"]["evidence_id"],
                "decision": variant["policies"]["scoped"]["decision"],
                "wrong_payment_method": variant["policies"]["scoped"]["wrong_payment_method"],
                "correct": variant["policies"]["scoped"]["correct"],
            }
            for language, variant in result["variants"].items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=Path(__file__).with_name("fixture.json"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    raw = args.fixture.read_bytes()
    fixture = json.loads(raw)
    run.validate_fixture(fixture)
    ranker = run.PolicyRanker(fixture["cards"])
    by_key = {lookup_key(card["scope"]): card for card in fixture["cards"]}
    situations = fixture["situations"]
    complete = [row for row in situations if all(value is not None for value in row["context"].values())]
    report = {
        "fixture_sha256": sha256(raw).hexdigest(),
        "complete_situations": len(complete),
        "weight_sweep": weight_sweep(ranker, complete),
        "exact_lookup": exact_lookup(by_key, situations),
        "stale_context": stale_context(ranker, complete),
        "implicit_payment_method": implicit_payment_method(ranker, by_key, situations),
    }
    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output is None:
        print(output)
    else:
        with args.output.open("x", encoding="utf-8") as destination:
            destination.write(f"{output}\n")


if __name__ == "__main__":
    main()
