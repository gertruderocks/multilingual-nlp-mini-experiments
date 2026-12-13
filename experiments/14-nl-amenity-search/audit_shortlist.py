"""Audit whether a lexical candidate cutoff hides verified amenity matches."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from run import (
    DISPLAY_LIMIT,
    amenity_status,
    build_index,
    build_parser,
    parse_query,
    rank,
    validate_fixture,
)


DEPTHS = {f"top_{depth}": depth for depth in range(1, 6)}
DEPTHS["full_cohort"] = None


def filter_shortlist(ranking, depth, status):
    shortlisted = ranking[:depth]
    displayed = [listing for listing in shortlisted if listing["status"] == status][:DISPLAY_LIMIT]
    if displayed:
        action = "search"
    elif len(shortlisted) < len(ranking):
        action = "empty_in_shortlist"
    else:
        action = "no_verified_match"
    return action, len(shortlisted), displayed


def score_shortlist(action, candidates_considered, displayed, expected_ids):
    listing_ids = [listing["listing_id"] for listing in displayed]
    retained = expected_ids.intersection(listing_ids)
    return {
        "action": action,
        "candidates_considered": candidates_considered,
        "listing_ids": listing_ids,
        "eligible_top1": bool(listing_ids and listing_ids[0] in expected_ids),
        "false_empty": bool(expected_ids and not listing_ids),
        "eligible_slots_retained": len(retained),
        "full_eligible_set_preserved": bool(expected_ids) and retained == expected_ids,
        "wrong_status": any(
            listing["status"] in ("yes", "no") and listing["listing_id"] not in expected_ids
            for listing in displayed
        ),
        "unknown_status": any(listing["status"] == "unknown" for listing in displayed),
    }


def summarize(cases, match_bearing_pairs, policy):
    outcomes = [case["policies"][policy] for case in cases]
    return {
        "eligible_top1": sum(outcome["eligible_top1"] for outcome in outcomes),
        "false_empty": sum(outcome["false_empty"] for outcome in outcomes),
        "eligible_slots_retained": sum(outcome["eligible_slots_retained"] for outcome in outcomes),
        "full_eligible_sets_preserved": sum(outcome["full_eligible_set_preserved"] for outcome in outcomes),
        "pairs_both_top1_eligible": sum(
            all(case["policies"][policy]["eligible_top1"] for case in pair) for pair in match_bearing_pairs
        ),
        "incomplete_empty": sum(outcome["action"] == "empty_in_shortlist" for outcome in outcomes),
        "correct_exhaustive_empty": sum(
            not case["expected_listing_ids"] and case["policies"][policy]["action"] == "no_verified_match"
            for case in cases
        ),
        "cases_with_wrong_status": sum(outcome["wrong_status"] for outcome in outcomes),
        "cases_with_unknown_status": sum(outcome["unknown_status"] for outcome in outcomes),
    }


def evaluate_shortlists(fixture, grammar):
    parser = build_parser(grammar)
    groups, queries = validate_fixture(fixture, set(grammar["phrases"]))
    cohorts = {group: {listing["id"]: listing for listing in listings} for group, listings in groups.items()}
    indexes = {group: build_index(listings) for group, listings in groups.items()}
    cases = []
    pairs = defaultdict(list)
    for query in queries:
        if query.get("slice") != "supported":
            continue
        expected = query["expected"]
        intent = parse_query(query["query"], parser)
        if expected["action"] != "search" or intent != (expected["amenity"], expected["value"]):
            raise ValueError(f"{query['id']}: supported query does not parse as expected")
        amenity, status = intent
        expected_ids = set(expected["listing_ids"])
        cohort = cohorts[query["group"]]
        ranking = [
            {"listing_id": name, "score": score, "status": amenity_status(cohort[name], amenity)}
            for name, score in rank(query["query"], indexes[query["group"]])
        ]
        case = {
            "id": query["id"],
            "group": query["group"],
            "query": query["query"],
            "pair_id": query.get("pair_id"),
            "parsed_intent": {"amenity": amenity, "value": status},
            "expected_listing_ids": expected["listing_ids"],
            "lexical_ranking": ranking,
            "policies": {
                policy: score_shortlist(*filter_shortlist(ranking, depth, status), expected_ids)
                for policy, depth in DEPTHS.items()
            },
        }
        cases.append(case)
        if case["pair_id"] is not None:
            pairs[case["pair_id"]].append(case)
    if not cases:
        raise ValueError("No supported queries to audit")
    match_bearing_pairs = [
        pair for pair in pairs.values() if len(pair) == 2 and all(case["expected_listing_ids"] for case in pair)
    ]
    queries_with_matches = sum(bool(case["expected_listing_ids"]) for case in cases)
    return {
        "schema_version": "1.0",
        "language": "nl",
        "candidate_depths": DEPTHS,
        "display_limit": DISPLAY_LIMIT,
        "summary": {
            "audited_queries": len(cases),
            "queries_with_verified_matches": queries_with_matches,
            "queries_without_verified_matches": len(cases) - queries_with_matches,
            "eligible_slots_possible": sum(min(DISPLAY_LIMIT, len(case["expected_listing_ids"])) for case in cases),
            "pairs_with_verified_matches": len(match_bearing_pairs),
            "policies": {policy: summarize(cases, match_bearing_pairs, policy) for policy in DEPTHS},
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
        **evaluate_shortlists(json.loads(fixture), json.loads(grammar)),
    }
    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output is None:
        print(output)
    else:
        with args.output.open("x", encoding="utf-8") as destination:
            destination.write(output + "\n")


if __name__ == "__main__":
    main()
