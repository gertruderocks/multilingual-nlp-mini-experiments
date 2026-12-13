"""Replay post-run clause diagnostics without changing the frozen evaluation."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from evaluate_clauses import assess, check_evidence, lookup_key, summarize, validate_fixture
from run import LANGUAGES, tokens


PURPOSE_TERMS = {
    "nl": {
        "rental_payment": {"huur", "huurprijs", "autohuur"},
        "security_deposit": {"borg", "waarborg", "borgsom"},
    },
    "fi": {
        "rental_payment": {"vuokra", "vuokran", "vuokraa", "vuokrahinta"},
        "security_deposit": {"vakuus", "vakuuden", "vakuutta", "vakuusmaksu"},
    },
}


def supplied_purpose(fixture: dict) -> dict:
    """Supply the gold purpose to isolate selection from localized evidence coverage."""
    validate_fixture(fixture)
    clauses = {clause["id"]: clause for clause in fixture["clauses"]}
    by_key_and_purpose = {
        (lookup_key(clause["lookup"]), clause["purpose"]): clause
        for clause in clauses.values()
    }
    traces = []
    for case in fixture["cases"]:
        purpose = case["expected_purpose"]
        selected = by_key_and_purpose[lookup_key(case["lookup"]), purpose]
        expected = clauses[case["expected_clause_id"]]
        canonical = selected["canonical_decision"]
        variants = {}
        for language in LANGUAGES:
            check = check_evidence(language, purpose, canonical, selected["localized"][language]["text"])
            outcome = {
                "selected_id": selected["id"],
                "action": canonical if check["status"] == "supports" else "review",
                "reason": check["status"],
                "quote": check["quote"],
            }
            variants[language] = {"policies": {"supplied_purpose": assess(outcome, expected, clauses, language)}}
        traces.append({
            "id": case["id"],
            "supplied_purpose": purpose,
            "expected_clause_id": expected["id"],
            "variants": variants,
        })
    return {"summary": summarize(traces, "supplied_purpose"), "cases": traces}


def purpose_probe(probe: dict) -> dict:
    variants = {}
    for language in LANGUAGES:
        question = probe["questions"][language]
        expected = probe["expected_purpose"][language]
        words = tokens(question).keys()
        hints = {
            purpose: sorted(terms & words)
            for purpose, terms in PURPOSE_TERMS[language].items()
            if terms & words
        }
        actual = next(iter(hints)) if len(hints) == 1 else "clarify"
        variants[language] = {
            "question": question,
            "expected": expected,
            "actual": actual,
            "hints": hints,
            "correct": actual == expected,
        }
    return {"id": probe["id"], "condition": probe["condition"], "variants": variants}


def purpose_probes(probes: list[dict]) -> dict:
    cases = [purpose_probe(probe) for probe in probes]
    outcomes = [variant for case in cases for variant in case["variants"].values()]
    return {
        "queries": len(outcomes),
        "correct_outcomes": sum(outcome["correct"] for outcome in outcomes),
        "targeted_clarifications": sum(outcome["expected"] == outcome["actual"] == "clarify" for outcome in outcomes),
        "unnecessary_clarifications": sum(
            outcome["actual"] == "clarify" and outcome["expected"] != "clarify" for outcome in outcomes
        ),
        "pairs": len(cases),
        "pairs_both_correct": sum(all(variant["correct"] for variant in case["variants"].values()) for case in cases),
        "cases": cases,
    }


def evidence_probe(probe: dict) -> dict:
    check = check_evidence(probe["language"], probe["purpose"], probe["canonical_decision"], probe["text"])
    actual = probe["canonical_decision"] if check["status"] == "supports" else "review"
    return {**probe, "actual_action": actual, "check": check, "correct": actual == probe["expected_action"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    parser.add_argument("--fixture", type=Path, default=here / "fixture.json")
    parser.add_argument("--probes", type=Path, default=here / "review-probes.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    fixture = args.fixture.read_bytes()
    probes_raw = args.probes.read_bytes()
    probes = json.loads(probes_raw)
    results = {
        "fixture_sha256": sha256(fixture).hexdigest(),
        "probes_sha256": sha256(probes_raw).hexdigest(),
        "supplied_purpose_oracle": supplied_purpose(json.loads(fixture)),
        "whole_token_purpose_probes": purpose_probes(probes["purpose_probes"]),
        "historical_evidence_probes": [evidence_probe(probe) for probe in probes["evidence_probes"]],
    }
    output = json.dumps(results, ensure_ascii=False, indent=2)
    if args.output is None:
        print(output)
    else:
        with args.output.open("x", encoding="utf-8") as report:
            report.write(f"{output}\n")


if __name__ == "__main__":
    main()
