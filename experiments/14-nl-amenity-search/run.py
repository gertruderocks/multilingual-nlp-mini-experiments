"""Score Dutch amenity queries against fictional listings."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import unicodedata


STATUSES = ("yes", "no", "unknown")
POLICIES = ("lexical", "known_only")
WORD = re.compile(r"[^\W_]+")
DISPLAY_LIMIT = 3


def normalize(text):
    text = unicodedata.normalize("NFC", text.casefold())
    return " ".join(text.strip().strip(".?!").split())


def named_records(records, kind):
    if not isinstance(records, list) or not records:
        raise ValueError(f"Expected at least one {kind}")
    result = {}
    for record in records:
        name = record.get("id") if isinstance(record, dict) else None
        if not isinstance(name, str) or not name.strip() or name in result:
            raise ValueError(f"Expected a unique nonempty {kind} ID")
        result[name] = record
    return result


def build_parser(grammar):
    """Compile whole supported questions to an amenity and requested status."""
    if grammar.get("schema_version") != "1.0" or grammar.get("language") != "nl":
        raise ValueError("Expected Dutch grammar schema 1.0")
    prefixes = grammar.get("prefixes")
    phrases = grammar.get("phrases")
    if (
        not isinstance(prefixes, list)
        or not prefixes
        or not all(isinstance(prefix, str) for prefix in prefixes)
        or not isinstance(phrases, dict)
        or not phrases
    ):
        raise ValueError("The grammar needs prefixes and amenity phrases")
    parser = {}
    for amenity, forms in phrases.items():
        if not amenity or not isinstance(forms, dict) or set(forms) != {"yes", "no"}:
            raise ValueError(f"Expected positive and negative phrases for {amenity!r}")
        for value, variants in forms.items():
            if not isinstance(variants, list) or not variants:
                raise ValueError(f"Expected at least one phrase for {amenity}/{value}")
            for phrase in variants:
                if not isinstance(phrase, str) or not normalize(phrase):
                    raise ValueError(f"Expected a nonempty phrase for {amenity}/{value}")
                for prefix in prefixes:
                    question = normalize(f"{prefix} {phrase}")
                    if question in parser:
                        raise ValueError(f"Duplicate normalized grammar question: {question!r}")
                    parser[question] = (amenity, value)
    return parser


def parse_query(query, parser):
    return parser.get(normalize(query))


def amenity_status(listing, amenity):
    return listing["amenities"].get(amenity, "unknown")


def validate_fixture(fixture, amenities):
    if fixture.get("schema_version") != "1.0" or fixture.get("language") != "nl":
        raise ValueError("Expected Dutch fixture schema 1.0")
    listings = named_records(fixture.get("listings"), "listing")
    queries = named_records(fixture.get("queries"), "query")
    groups = defaultdict(list)
    for name, listing in listings.items():
        if not all(
            isinstance(listing.get(field), str) and listing[field].strip()
            for field in ("group", "name", "text")
        ):
            raise ValueError(f"{name}: expected group, name and description")
        statuses = listing.get("amenities")
        if (
            not isinstance(statuses, dict)
            or not statuses.keys() <= amenities
            or any(status not in STATUSES for status in statuses.values())
        ):
            raise ValueError(f"{name}: invalid amenity status")
        groups[listing["group"]].append(listing)

    pairs = defaultdict(list)
    for name, case in queries.items():
        if case.get("group") not in groups:
            raise ValueError(f"{name}: unknown listing group")
        if not isinstance(case.get("query"), str) or not normalize(case["query"]):
            raise ValueError(f"{name}: missing query")
        expected = case.get("expected")
        if not isinstance(expected, dict) or not isinstance(expected.get("listing_ids"), list):
            raise ValueError(f"{name}: missing expected outcome or listing IDs")
        if expected.get("action") == "search":
            amenity = expected.get("amenity")
            value = expected.get("value")
            if amenity not in amenities or value not in ("yes", "no"):
                raise ValueError(f"{name}: invalid expected intent")
            eligible_ids = sorted(
                listing["id"] for listing in groups[case["group"]]
                if amenity_status(listing, amenity) == value
            )
            ids = expected["listing_ids"]
            if not all(isinstance(item, str) for item in ids) or sorted(ids) != eligible_ids:
                raise ValueError(f"{name}: expected listing IDs disagree with the catalog")
        elif expected.get("action") != "clarify" or expected["listing_ids"]:
            raise ValueError(f"{name}: clarification must have no expected listing IDs")
        pair = case.get("pair_id")
        if pair is not None:
            if not isinstance(pair, str) or not pair.strip() or expected["action"] != "search":
                raise ValueError(f"{name}: invalid paired query")
            pairs[pair].append(case)

    for name, pair in pairs.items():
        if (
            len(pair) != 2
            or len({(case["group"], case["expected"]["amenity"]) for case in pair}) != 1
            or {case["expected"]["value"] for case in pair} != {"yes", "no"}
        ):
            raise ValueError(f"{name}: expected opposing intents for the same amenity and group")
    return groups, list(queries.values())


def tokenize(text):
    return Counter(WORD.findall(normalize(text)))


def unit_vector(counts, weights):
    values = {word: count * weights[word] for word, count in counts.items() if word in weights}
    norm = math.sqrt(math.fsum(value * value for value in values.values()))
    return {word: value / norm for word, value in values.items()} if norm else {}


def build_index(listings):
    documents = {listing["id"]: tokenize(f"{listing['name']} {listing['text']}") for listing in listings}
    document_frequency = Counter(word for document in documents.values() for word in document)
    weights = {word: math.log((1 + len(documents)) / (1 + count)) + 1 for word, count in document_frequency.items()}
    return weights, {name: unit_vector(document, weights) for name, document in documents.items()}


def rank(query, index):
    weights, documents = index
    vector = unit_vector(tokenize(query), weights)
    scores = {
        name: round(math.fsum(value * document.get(word, 0) for word, value in vector.items()), 12)
        for name, document in documents.items()
    }
    return sorted(scores.items(), key=lambda result: (-result[1], result[0]))


def choose(query, parser, cohort, index):
    # No case labels are passed to retrieval or to the amenity filter.
    ranked = rank(query, index)
    lexical = ("search", ranked[:DISPLAY_LIMIT])
    intent = parse_query(query, parser)
    if intent is None:
        return intent, {"lexical": lexical, "known_only": ("clarify", [])}
    amenity, value = intent
    eligible = [result for result in ranked if amenity_status(cohort[result[0]], amenity) == value]
    action = "search" if eligible else "no_verified_match"
    return intent, {"lexical": lexical, "known_only": (action, eligible[:DISPLAY_LIMIT])}


def score(action, hits, expected, cohort, correct_intent):
    expected_ids = set(expected["listing_ids"])
    amenity = expected.get("amenity") if expected["action"] == "search" else None
    top = [
        {"listing_id": name, "score": value, "status": amenity_status(cohort[name], amenity) if amenity else None}
        for name, value in hits
    ]
    eligible_top1 = bool(top and top[0]["listing_id"] in expected_ids)
    wrong = [row["listing_id"] for row in top if row["status"] in ("yes", "no") and row["listing_id"] not in expected_ids]
    unknown = [row["listing_id"] for row in top if row["status"] == "unknown"]
    expected_action = expected["action"]
    if expected_action == "search" and not expected_ids:
        expected_action = "no_verified_match"
    dispositions_match = (action == "search" and eligible_top1 and not wrong and not unknown
                          if expected_action == "search" else action == expected_action and not top)
    return {
        "action": action,
        "top3": top,
        "correct": correct_intent and dispositions_match,
        "eligible_top1": eligible_top1,
        "wrong_status": bool(wrong),
        "unknown_status": bool(unknown),
        "wrong_status_ids": wrong,
        "unknown_status_ids": unknown,
    }


def summarize(cases, policy):
    rows = [case["policies"][policy] for case in cases]
    pairs = defaultdict(list)
    for case in cases:
        if case["pair_id"] is not None:
            pairs[case["pair_id"]].append(case)
    pairs_with_matches = [
        pair for pair in pairs.values() if all(case["expected"]["listing_ids"] for case in pair)
    ]
    return {
        "queries": len(cases),
        "correct": sum(row["correct"] for row in rows),
        "eligible_top1": sum(row["eligible_top1"] for row in rows),
        "searches_with_verified_matches": sum(bool(case["expected"]["listing_ids"]) for case in cases),
        "cases_with_wrong_status": sum(row["wrong_status"] for row in rows),
        "cases_with_unknown_status": sum(row["unknown_status"] for row in rows),
        "correct_clarifications": sum(row["correct"] and row["action"] == "clarify" for row in rows),
        "correct_no_verified_matches": sum(row["correct"] and row["action"] == "no_verified_match" for row in rows),
        "pairs": len(pairs),
        "pairs_both_correct": sum(
            all(case["policies"][policy]["correct"] for case in pair) for pair in pairs.values()
        ),
        "pairs_with_verified_matches": len(pairs_with_matches),
        "pairs_both_top1_eligible": sum(
            all(case["policies"][policy]["eligible_top1"] for case in pair) for pair in pairs_with_matches
        ),
    }


def evaluate(fixture, grammar):
    parser = build_parser(grammar)
    groups, queries = validate_fixture(fixture, set(grammar["phrases"]))
    cohorts = {group: {item["id"]: item for item in items} for group, items in groups.items()}
    indexes = {group: build_index(items) for group, items in groups.items()}
    cases = []
    for case in queries:
        group = case["group"]
        query = case["query"]
        intent, outcomes = choose(query, parser, cohorts[group], indexes[group])
        expected = case["expected"]
        expected_intent = (expected["amenity"], expected["value"]) if expected["action"] == "search" else None
        parser_correct = intent == expected_intent
        cases.append({
            "id": case["id"],
            "group": group,
            "slice": case.get("slice"),
            "query": query,
            "pair_id": case.get("pair_id"),
            "expected": expected,
            "parsed_intent": {"amenity": intent[0], "value": intent[1]} if intent else None,
            "parser_correct": parser_correct,
            "policies": {
                policy: score(action, hits, expected, cohorts[group], policy == "lexical" or parser_correct)
                for policy, (action, hits) in outcomes.items()
            },
        })
    return {
        "schema_version": "1.0",
        "language": "nl",
        "summary": {
            "parser": {
                "queries": len(cases),
                "correct": sum(case["parser_correct"] for case in cases),
                "intents_expected": sum(case["expected"]["action"] == "search" for case in cases),
                "intents_parsed_correctly": sum(
                    case["parser_correct"] and case["expected"]["action"] == "search" for case in cases
                ),
                "clarifications_expected": sum(case["expected"]["action"] == "clarify" for case in cases),
                "clarifications_correct": sum(
                    case["parser_correct"] and case["expected"]["action"] == "clarify" for case in cases
                ),
            },
            "policies": {policy: summarize(cases, policy) for policy in POLICIES},
        },
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    parser.add_argument("--fixture", type=Path, default=here / "fixture.json")
    parser.add_argument("--grammar", type=Path, default=here / "grammar.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    fixture = args.fixture.read_bytes()
    grammar = args.grammar.read_bytes()
    report = {
        "fixture_sha256": sha256(fixture).hexdigest(),
        "grammar_sha256": sha256(grammar).hexdigest(),
        **evaluate(json.loads(fixture), json.loads(grammar)),
    }
    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output is None:
        print(output)
    else:
        with args.output.open("x", encoding="utf-8") as destination:
            destination.write(output + "\n")


if __name__ == "__main__":
    main()
