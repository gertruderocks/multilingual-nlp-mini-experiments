"""Evaluate clause selection and localized evidence within a rental lookup key."""

from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

from run import (
    CARD_DECISIONS,
    LANGUAGES,
    METADATA_FIELDS,
    PolicyRanker,
    indexed_records,
    nonempty_text,
    validate_bilingual,
    validate_metadata,
)


PURPOSES = ("rental_payment", "security_deposit")
POLICIES = ("lookup_only", "rank_only", "rank_guarded")
GOLD_CLASSES = ("supports", "contradicts", "missing")
SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+|\n+")
EVIDENCE = {
    "nl": {
        "rental_payment": {
            "accept": "Voor de huurprijs mag u deze kaart gebruiken.",
            "deny": "Voor de huurprijs mag u deze kaart niet gebruiken.",
        },
        "security_deposit": {
            "accept": "Voor de borg mag u deze kaart gebruiken.",
            "deny": "Voor de borg mag u deze kaart niet gebruiken.",
        },
    },
    "fi": {
        "rental_payment": {
            "accept": "Vuokran voi maksaa tällä kortilla.",
            "deny": "Vuokraa ei voi maksaa tällä kortilla.",
        },
        "security_deposit": {
            "accept": "Vakuuden voi maksaa tällä kortilla.",
            "deny": "Vakuutta ei voi maksaa tällä kortilla.",
        },
    },
}


def normalized_sentence(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split())).casefold()


def check_evidence(language: str, purpose: str, canonical_decision: str, text: str) -> dict:
    """Check a selected clause's controlled wording against its canonical decision.

    The purpose labels the clause being checked. This function does not infer the
    user's intended purpose, even when the selected clause has explicit support.
    """
    templates = {
        normalized_sentence(sentence): decision
        for decision, sentence in EVIDENCE[language][purpose].items()
    }
    matches = {}
    for sentence in SENTENCE_BOUNDARY.split(text):
        decision = templates.get(normalized_sentence(sentence))
        if decision is not None:
            matches.setdefault(decision, sentence.strip())
    if len(matches) > 1:
        return {"status": "conflicting", "quote": None}
    if not matches:
        return {"status": "unrecognized", "quote": None}
    decision, quote = next(iter(matches.items()))
    status = "supports" if decision == canonical_decision else "contradicts"
    return {"status": status, "quote": quote}


def lookup_key(scope: dict) -> tuple[str, ...]:
    return tuple(scope[field] for field in METADATA_FIELDS)


def validate_fixture(fixture: dict) -> None:
    if not isinstance(fixture, dict) or fixture.get("schema_version") != "1.0":
        raise ValueError("Expected clause fixture schema version 1.0")
    if fixture.get("languages") != list(LANGUAGES):
        raise ValueError("The clause fixture must specify Dutch and Finnish")
    clauses = indexed_records(fixture.get("clauses"), "clause")
    cases = indexed_records(fixture.get("cases"), "case")
    purposes_by_key = defaultdict(set)
    for clause_id, clause in clauses.items():
        lookup = clause.get("lookup")
        validate_metadata(lookup, f"clause {clause_id}", allow_missing=False)
        purpose = clause.get("purpose")
        if purpose not in PURPOSES or clause.get("canonical_decision") not in CARD_DECISIONS:
            raise ValueError(f"Clause {clause_id} needs a recognized purpose and decision")
        purposes = purposes_by_key[lookup_key(lookup)]
        if purpose in purposes:
            raise ValueError(f"Clause {clause_id} duplicates a lookup key and purpose")
        purposes.add(purpose)
        localized = clause.get("localized")
        if not isinstance(localized, dict) or set(localized) != set(LANGUAGES):
            raise ValueError(f"Clause {clause_id} must include both localizations")
        for language, entry in localized.items():
            if (
                not isinstance(entry, dict)
                or not nonempty_text(entry.get("text"))
                or entry.get("gold_support") not in GOLD_CLASSES
                or not nonempty_text(entry.get("gold_note"))
            ):
                raise ValueError(f"Clause {clause_id}.{language} needs text and a gold support label and note")
    if any(purposes != set(PURPOSES) for purposes in purposes_by_key.values()):
        raise ValueError("Each lookup key must include one rental-payment and one security-deposit clause")

    seen_targets = set()
    for case_id, case in cases.items():
        lookup = case.get("lookup")
        validate_metadata(lookup, f"case {case_id}", allow_missing=False)
        validate_bilingual(case.get("queries"), f"case {case_id}")
        expected_id = case.get("expected_clause_id")
        expected = clauses.get(expected_id) if nonempty_text(expected_id) else None
        if (
            expected is None
            or expected["lookup"] != lookup
            or expected["purpose"] != case.get("expected_purpose")
            or expected_id in seen_targets
        ):
            raise ValueError(f"Case {case_id} must name a unique expected clause with matching key and purpose")
        seen_targets.add(expected_id)
    if seen_targets != clauses.keys():
        raise ValueError("The fixture must provide exactly one paired case for each clause")


def choose_policies(ranked: list[dict], cards: dict, language: str) -> dict:
    selected_id = ranked[0]["card_id"]
    card = cards[selected_id]
    canonical = card["decision"]
    check = check_evidence(language, card["purpose"], canonical, card["text"][language])
    return {
        "lookup_only": {
            "selected_id": None,
            "action": "review",
            "reason": "unresolved_clause_purpose",
            "quote": None,
        },
        "rank_only": {
            "selected_id": selected_id,
            "action": canonical,
            "reason": "top_ranked_clause",
            "quote": None,
        },
        "rank_guarded": {
            "selected_id": selected_id,
            "action": canonical if check["status"] == "supports" else "review",
            "reason": check["status"],
            "quote": check["quote"],
        },
    }


def assess(outcome: dict, expected: dict, clauses: dict, language: str) -> dict:
    selected_id = outcome["selected_id"]
    selected_gold = clauses[selected_id]["localized"][language]["gold_support"] if selected_id else None
    correct_clause = selected_id == expected["id"]
    gold_support = expected["localized"][language]["gold_support"]
    expected_action = expected["canonical_decision"] if gold_support == "supports" else "review"
    answered = outcome["action"] in CARD_DECISIONS
    appropriate = correct_clause and outcome["action"] == expected_action
    return {
        **outcome,
        "selected_gold_support": selected_gold,
        "correct_clause": correct_clause,
        "answered": answered,
        "appropriate": appropriate,
        "correct_supported_answer": appropriate and answered,
        "correct_review_of_unsupported_target": appropriate and not answered,
        "wrong_clause_answer": answered and not correct_clause,
        "answer_with_unsupported_localization": answered and selected_gold != "supports",
        "unnecessary_review": outcome["action"] == "review" and gold_support == "supports",
    }


def evaluate(fixture: dict) -> dict:
    validate_fixture(fixture)
    clauses = {clause["id"]: clause for clause in fixture["clauses"]}
    cards = {
        clause_id: {
            "id": clause_id,
            "scope": clause["lookup"],
            "purpose": clause["purpose"],
            "decision": clause["canonical_decision"],
            "text": {language: entry["text"] for language, entry in clause["localized"].items()},
        }
        for clause_id, clause in clauses.items()
    }
    ranker = PolicyRanker(list(cards.values()))
    traces = []
    for case in fixture["cases"]:
        lookup = case["lookup"]
        variants = {}
        for language, query in case["queries"].items():
            ranked = [
                hit for hit in ranker.rank(query, language, lookup)
                if cards[hit["card_id"]]["scope"] == lookup
            ]
            outcomes = choose_policies(ranked, cards, language)
            expected = clauses[case["expected_clause_id"]]
            gold = expected["localized"][language]
            variants[language] = {
                "query": query,
                "gold_support": gold["gold_support"],
                "gold_note": gold["gold_note"],
                "expected_action": expected["canonical_decision"] if gold["gold_support"] == "supports" else "review",
                "ranked": [{"clause_id": hit["card_id"], "score": hit["score"]} for hit in ranked],
                "policies": {
                    policy: assess(outcome, expected, clauses, language)
                    for policy, outcome in outcomes.items()
                },
            }
        traces.append({
            "id": case["id"],
            "lookup": lookup,
            "expected_clause_id": case["expected_clause_id"],
            "expected_purpose": case["expected_purpose"],
            "canonical_decision": expected["canonical_decision"],
            "variants": variants,
        })
    return {
        "schema_version": "1.0",
        "languages": list(LANGUAGES),
        "summary": {policy: summarize(traces, policy) for policy in POLICIES},
        "cases": traces,
    }


def summarize(cases: list[dict], policy: str) -> dict:
    results = [variant["policies"][policy] for case in cases for variant in case["variants"].values()]
    return {
        "queries": len(results),
        "selected_correct_clause": sum(result["correct_clause"] for result in results),
        "answers": sum(result["answered"] for result in results),
        "correct_supported_answers": sum(result["correct_supported_answer"] for result in results),
        "correct_reviews_of_unsupported_targets": sum(
            result["correct_review_of_unsupported_target"] for result in results
        ),
        "wrong_clause_answers": sum(result["wrong_clause_answer"] for result in results),
        "answers_with_unsupported_localization": sum(
            result["answer_with_unsupported_localization"] for result in results
        ),
        "unnecessary_reviews_on_supported_targets": sum(result["unnecessary_review"] for result in results),
        "appropriate_actions": sum(result["appropriate"] for result in results),
        "pairs": len(cases),
        "pairs_both_appropriate": sum(
            all(variant["policies"][policy]["appropriate"] for variant in case["variants"].values())
            for case in cases
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=Path(__file__).with_name("fixture.json"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    raw = args.fixture.read_bytes()
    result = {"fixture_sha256": sha256(raw).hexdigest(), **evaluate(json.loads(raw))}
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output is None:
        print(output)
    else:
        with args.output.open("x", encoding="utf-8") as report:
            report.write(f"{output}\n")


if __name__ == "__main__":
    main()
