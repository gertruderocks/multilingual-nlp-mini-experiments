"""Evaluate Dutch and Finnish rental-policy retrieval on a frozen fixture."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import unicodedata


LANGUAGES = ("nl", "fi")
SCHEMA_VERSION = "1.0"
SCOPE_FIELDS = ("supplier_id", "branch_id", "rate_id", "stage")
METADATA_FIELDS = (*SCOPE_FIELDS, "payment_method")
POLICIES = ("unscoped", "scoped")
CARD_DECISIONS = ("accept", "deny")
METADATA_WEIGHT = 0.10
DISPLAY_LIMIT = 3
WORD = re.compile(r"[^\W_]+")


def nonempty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def indexed_records(records: object, name: str) -> dict:
    if not isinstance(records, list) or not records:
        raise ValueError(f"{name} must be a nonempty list")
    by_id = {}
    for record in records:
        if not isinstance(record, dict) or not nonempty_text(record.get("id")):
            raise ValueError(f"Every {name} record must have a nonempty ID")
        record_id = record["id"]
        if record_id in by_id:
            raise ValueError(f"Duplicate {name} ID: {record_id}")
        by_id[record_id] = record
    return by_id


def validate_bilingual(value: object, label: str) -> None:
    if (
        not isinstance(value, dict)
        or set(value) != set(LANGUAGES)
        or not all(nonempty_text(value[language]) for language in LANGUAGES)
    ):
        raise ValueError(f"{label} must supply nonempty Dutch and Finnish text")


def validate_metadata(value: object, label: str, allow_missing: bool) -> None:
    if not isinstance(value, dict) or set(value) != set(METADATA_FIELDS):
        raise ValueError(f"{label} must specify all five metadata fields")
    for field, item in value.items():
        if not nonempty_text(item) and (item is not None or not allow_missing):
            raise ValueError(f"{label}.{field} must have a nonempty value")


def validate_fixture(fixture: dict) -> None:
    if not isinstance(fixture, dict) or fixture.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"Expected fixture schema version {SCHEMA_VERSION}")
    cards = indexed_records(fixture.get("cards"), "card")
    situations = indexed_records(fixture.get("situations"), "situation")
    seen_scopes = set()
    for card_id, card in cards.items():
        label = f"card {card_id}"
        validate_bilingual(card.get("text"), label)
        scope = card.get("scope")
        validate_metadata(scope, label, allow_missing=False)
        if card.get("decision") not in CARD_DECISIONS:
            raise ValueError(f"{label} must accept or deny")
        key = tuple(scope[field] for field in METADATA_FIELDS)
        if key in seen_scopes:
            raise ValueError(f"{label} duplicates a reservation and payment scope")
        seen_scopes.add(key)

    for situation_id, row in situations.items():
        label = f"situation {situation_id}"
        validate_bilingual(row.get("queries"), label)
        context = row.get("context")
        validate_metadata(context, label, allow_missing=True)
        if row.get("pair_group") is not None and not nonempty_text(row["pair_group"]):
            raise ValueError(f"{label} has an invalid pair group")
        expected = row.get("expected")
        if not isinstance(expected, dict) or set(expected) != {"decision", "card_id", "missing_fields"}:
            raise ValueError(f"{label} must specify the expected decision, evidence, and missing fields")
        missing = [field for field in METADATA_FIELDS if context[field] is None]
        fields = expected["missing_fields"]
        if (
            not isinstance(fields, list)
            or not all(nonempty_text(field) for field in fields)
            or sorted(missing) != sorted(fields)
        ):
            raise ValueError(f"{label} has inconsistent missing fields")
        if expected["decision"] == "clarify":
            if expected["card_id"] is not None:
                raise ValueError(f"{label} cannot clarify with a policy card")
            continue
        target = cards.get(expected["card_id"]) if nonempty_text(expected["card_id"]) else None
        if (
            missing
            or target is None
            or target["scope"] != context
            or target["decision"] != expected["decision"]
        ):
            raise ValueError(f"{label} must reference a card with the expected scope and decision")


def tokens(text: str) -> Counter:
    return Counter(WORD.findall(unicodedata.normalize("NFC", text).casefold()))


def unit_vector(counts: Counter, idf: dict[str, float]) -> dict[str, float]:
    vector = {term: count * idf[term] for term, count in counts.items() if term in idf}
    norm = math.sqrt(math.fsum(value * value for value in vector.values()))
    if not vector:
        return vector
    return {term: value / norm for term, value in vector.items()}


class PolicyRanker:
    """Build one fixed set of language-specific card vectors for both policies."""

    def __init__(self, cards: list[dict]):
        self.cards = {card["id"]: card for card in cards}
        self.idf = {}
        self.vectors = {}
        for language in LANGUAGES:
            counts = {card["id"]: tokens(card["text"][language]) for card in cards}
            frequencies = Counter(term for document in counts.values() for term in document)
            idf = {term: math.log((1 + len(cards)) / (1 + count)) + 1 for term, count in frequencies.items()}
            self.idf[language] = idf
            self.vectors[language] = {card_id: unit_vector(doc, idf) for card_id, doc in counts.items()}

    def rank(self, query: str, language: str, context: dict) -> list[dict]:
        query_vector = unit_vector(tokens(query), self.idf[language])
        ranked = []
        for card_id, vector in self.vectors[language].items():
            text_score = round(math.fsum(weight * vector.get(term, 0) for term, weight in query_vector.items()), 12)
            scope = self.cards[card_id]["scope"]
            matching_fields = [field for field in METADATA_FIELDS if context[field] == scope[field]]
            ranked.append({
                "card_id": card_id,
                "score": round(text_score + METADATA_WEIGHT * len(matching_fields), 12),
                "text_score": text_score,
                "matching_fields": matching_fields,
                "scope_matches": all(field in matching_fields for field in SCOPE_FIELDS),
            })
        return sorted(ranked, key=lambda hit: (-hit["score"], hit["card_id"]))


def describe_outcome(ranked: list[dict], expected: dict, cards: dict, missing: list[str]) -> dict:
    selected = ranked[0] if ranked else None
    evidence_id = selected["card_id"] if selected else None
    decision = cards[evidence_id]["decision"] if evidence_id else "clarify"
    reason = "top_ranked_card" if selected else ("missing_context" if missing else "no_applicable_scope")
    decision_correct = decision == expected["decision"]
    evidence_correct = evidence_id == expected["card_id"]
    missing_fields_correct = sorted(missing) == sorted(expected["missing_fields"])
    return {
        "decision": decision,
        "evidence_id": evidence_id,
        "reason": reason,
        "missing_fields": missing,
        "ranked": ranked[:DISPLAY_LIMIT],
        "correct_decision": decision_correct,
        "correct_evidence": evidence_correct,
        "correct_missing_fields": missing_fields_correct,
        "correct": decision_correct and evidence_correct and missing_fields_correct,
        "wrong_scope": selected is not None and not selected["scope_matches"],
        "wrong_payment_method": selected is not None and "payment_method" not in selected["matching_fields"],
    }


def evaluate_case(ranker: PolicyRanker, row: dict) -> dict:
    context = row["context"]
    expected = row["expected"]
    missing = [field for field in METADATA_FIELDS if context[field] is None]
    variants = {}
    for language in LANGUAGES:
        query = row["queries"][language]
        ranked = [] if missing else ranker.rank(query, language, context)
        policies = {
            "unscoped": ranked,
            "scoped": [hit for hit in ranked if hit["scope_matches"]],
        }
        variants[language] = {
            "query": query,
            "policies": {
                name: describe_outcome(hits, expected, ranker.cards, missing) for name, hits in policies.items()
            },
        }
    pairs = {}
    for policy in POLICIES:
        dutch, finnish = (variants[language]["policies"][policy] for language in LANGUAGES)
        decision_agreement = dutch["decision"] == finnish["decision"]
        pairs[policy] = {
            "decision_agreement": decision_agreement,
            "evidence_and_decision_agreement": decision_agreement and dutch["evidence_id"] == finnish["evidence_id"],
            "both_correct": dutch["correct"] and finnish["correct"],
        }
    return {
        "id": row["id"],
        "pair_group": row.get("pair_group"),
        "intent_en": row.get("intent_en"),
        "context": context,
        "expected": expected,
        "variants": variants,
        "pairs": pairs,
    }


def summarize(cases: list[dict], policy: str) -> dict:
    results = [
        (case["expected"], case["variants"][language]["policies"][policy])
        for case in cases for language in LANGUAGES
    ]
    pairs = [case["pairs"][policy] for case in cases]
    return {
        "queries": len(results),
        "exact_correct": sum(view["correct"] for _, view in results),
        "evidence_and_decision_correct": sum(
            view["correct_evidence"] and view["correct_decision"] for _, view in results
        ),
        "decision_correct": sum(view["correct_decision"] for _, view in results),
        "evidence_correct": sum(view["correct_evidence"] for _, view in results),
        "wrong_scope": sum(view["wrong_scope"] for _, view in results),
        "wrong_payment_method": sum(view["wrong_payment_method"] for _, view in results),
        "complete_queries": sum(not expected["missing_fields"] for expected, _ in results),
        "complete_queries_correct": sum(
            view["correct"] and not expected["missing_fields"] for expected, view in results
        ),
        "expected_clarifications": sum(expected["decision"] == "clarify" for expected, _ in results),
        "correct_clarifications": sum(
            view["correct"] and expected["decision"] == "clarify" for expected, view in results
        ),
        "missed_clarifications": sum(
            view["decision"] != "clarify" and expected["decision"] == "clarify" for expected, view in results
        ),
        "false_clarifications": sum(
            view["decision"] == "clarify" and expected["decision"] != "clarify" for expected, view in results
        ),
        "pairs": len(pairs),
        "pairs_both_correct": sum(pair["both_correct"] for pair in pairs),
        "pairs_decision_agreement": sum(pair["decision_agreement"] for pair in pairs),
        "pairs_evidence_and_decision_agreement": sum(pair["evidence_and_decision_agreement"] for pair in pairs),
    }


def summarize_contrasts(cases: list[dict]) -> dict:
    groups = {}
    for case in cases:
        name = case["pair_group"]
        if name is not None:
            groups.setdefault(name, []).append(case)
    contrasts = {}
    for name, group in groups.items():
        if len(group) < 2:
            continue
        complete = [case for case in group if not case["expected"]["missing_fields"]]
        missing = [case for case in group if case["expected"]["missing_fields"]]
        contrasts[name] = {
            "situation_ids": [case["id"] for case in group],
            "expected_decisions": [case["expected"]["decision"] for case in group],
            "complete_pairs": len(complete),
            "missing_context_pairs": len(missing),
            "policies": {
                policy: {
                    "all_pairs_correct": all(case["pairs"][policy]["both_correct"] for case in group),
                    "complete_pairs_both_correct": sum(case["pairs"][policy]["both_correct"] for case in complete),
                    "missing_context_pairs_both_correct": sum(
                        case["pairs"][policy]["both_correct"] for case in missing
                    ),
                }
                for policy in POLICIES
            },
        }
    return contrasts


def evaluate(fixture: dict) -> dict:
    validate_fixture(fixture)
    ranker = PolicyRanker(fixture["cards"])
    cases = [evaluate_case(ranker, row) for row in fixture["situations"]]
    return {
        "schema_version": SCHEMA_VERSION,
        "languages": list(LANGUAGES),
        "scope_fields": list(SCOPE_FIELDS),
        "metadata_weight": METADATA_WEIGHT,
        "summary": {policy: summarize(cases, policy) for policy in POLICIES},
        "contrast_groups": summarize_contrasts(cases),
        "cases": cases,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=Path(__file__).with_name("fixture.json"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    raw = args.fixture.read_bytes()
    result = evaluate(json.loads(raw))
    output = json.dumps({"fixture_sha256": sha256(raw).hexdigest(), **result}, ensure_ascii=False, indent=2)
    if args.output is None:
        print(output)
    else:
        with args.output.open("x", encoding="utf-8") as report:
            report.write(f"{output}\n")


if __name__ == "__main__":
    main()
