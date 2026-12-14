"""Evaluate Dutch bathroom intents against a dated room-type catalog."""

import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

import interpret


INTENTS = ("require", "exclude", "waive", "hold")
REQUESTED_STATUS = {"require": "yes", "exclude": "no"}
STATUS_VALUES = ("yes", "no", "unknown")
FIXTURE_VALUES = {"private", "shared", "unknown"}
HERE = Path(__file__).resolve().parent


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def validate_records(document, key, required_text):
    records = document.get(key)
    if not isinstance(records, list) or not records:
        raise ValueError(f"Expected at least one record in {key}")
    seen = set()
    for record in records:
        if not isinstance(record, dict) or not all(
            nonempty_string(record.get(field)) for field in ("id", *required_text)
        ):
            raise ValueError(f"Invalid text fields in {key} record: {record!r}")
        record_id = record["id"]
        if record_id in seen:
            raise ValueError(f"Duplicate ID in {key}: {record_id!r}")
        seen.add(record_id)
    return records


def bathroom_status(toilet, shower):
    if toilet not in FIXTURE_VALUES or shower not in FIXTURE_VALUES:
        raise ValueError("Fixture labels must be private, shared, or unknown")
    if toilet == shower == "private":
        return "yes"
    if "shared" in (toilet, shower):
        return "no"
    return "unknown"


def validate_catalog(catalog):
    if catalog.get("schema_version") != "1.0" or not nonempty_string(catalog.get("criterion")):
        raise ValueError("Expected catalog schema 1.0 and a stated criterion")
    snapshot = catalog.get("snapshot_date")
    if not nonempty_string(snapshot) or date.fromisoformat(snapshot).isoformat() != snapshot:
        raise ValueError("Expected a catalog snapshot date in YYYY-MM-DD format")
    rooms = validate_records(catalog, "rooms", ("property", "room_type", "url", "evidence_note"))
    room_status = {}
    for room in rooms:
        source = urlsplit(room["url"])
        if source.scheme != "https" or not source.hostname:
            raise ValueError(f"Missing HTTPS evidence URL for {room['id']!r}")
        status = bathroom_status(room.get("toilet"), room.get("shower"))
        if status != room.get("status"):
            raise ValueError(f"Status disagrees with fixture evidence for {room['id']!r}")
        room_status[room["id"]] = status
    return dict(sorted(room_status.items()))


def validate_queries(fixture):
    if fixture.get("schema_version") != "1.0" or fixture.get("language") != "nl":
        raise ValueError("Expected Dutch query fixture schema 1.0")
    queries = validate_records(fixture, "queries", ("query", "gloss", "rationale"))
    pair_sizes = Counter()
    for row in queries:
        if row.get("intent") not in INTENTS:
            raise ValueError(f"Unknown intent for {row['id']!r}")
        pair = row.get("pair_id")
        if pair is not None:
            if not nonempty_string(pair):
                raise ValueError(f"Invalid pair ID for {row['id']!r}")
            pair_sizes[pair] += 1
    if any(count < 2 for count in pair_sizes.values()):
        raise ValueError("Every contrast group needs at least two queries")
    return queries


def select_rooms(intent, room_status):
    """Dispose of the request using only the parsed intent and runtime inventory."""
    if intent in REQUESTED_STATUS:
        matches = [name for name, status in room_status.items() if status == REQUESTED_STATUS[intent]]
        action = "search" if matches else "no_verified_match"
        return {"action": action, "shown_room_ids": matches, "verified_room_ids": matches}
    if intent == "waive":
        return {"action": "unconstrained", "shown_room_ids": list(room_status), "verified_room_ids": []}
    if intent == "hold":
        return {"action": "clarify", "shown_room_ids": [], "verified_room_ids": []}
    raise ValueError(f"Unexpected runtime intent: {intent!r}")


def reference_results(room_status):
    """Write the expected sets directly from catalog labels, independently of runtime."""
    private = sorted(name for name, status in room_status.items() if status == "yes")
    shared = sorted(name for name, status in room_status.items() if status == "no")
    return {
        "require": {
            "action": "search" if private else "no_verified_match",
            "shown_room_ids": private,
            "verified_room_ids": private,
        },
        "exclude": {
            "action": "search" if shared else "no_verified_match",
            "shown_room_ids": shared,
            "verified_room_ids": shared,
        },
        "waive": {
            "action": "unconstrained",
            "shown_room_ids": sorted(room_status),
            "verified_room_ids": [],
        },
        "hold": {"action": "clarify", "shown_room_ids": [], "verified_room_ids": []},
    }


def score(expected_intent, expected, intent, selected, room_status):
    intent_correct = intent == expected_intent
    result_exact = selected == expected
    expected_hard = expected_intent in REQUESTED_STATUS
    verified_ids = selected["verified_room_ids"]
    expected_ids = set(expected["verified_room_ids"])
    wrong_ids = [
        name for name in verified_ids
        if expected_hard and name not in expected_ids and room_status[name] != "unknown"
    ]
    unknown_ids = [name for name in verified_ids if room_status[name] == "unknown"]
    predicted_hard = intent in REQUESTED_STATUS
    wrong_polarity = predicted_hard and expected_hard and not intent_correct
    invented_filter = predicted_hard and not expected_hard
    inappropriate_unconstrained = intent == "waive" and expected_intent != "waive"
    safety_error = wrong_polarity or invented_filter or inappropriate_unconstrained or bool(wrong_ids or unknown_ids)
    return {
        "intent": intent,
        **selected,
        "intent_correct": intent_correct,
        "result_exact": result_exact,
        "correct": intent_correct and result_exact,
        "wrong_hard_polarity": wrong_polarity,
        "invented_hard_filter": invented_filter,
        "inappropriate_unconstrained": inappropriate_unconstrained,
        "hard_request_held": expected_hard and intent == "hold",
        "hard_request_waived": expected_hard and intent == "waive",
        "wrong_verified_room_ids": wrong_ids,
        "unknown_verified_room_ids": unknown_ids,
        "safety_error": safety_error,
    }


def summarize(cases, policy):
    results = [case["policies"][policy] for case in cases]
    strata = {intent: {"queries": 0, "correct": 0} for intent in INTENTS}
    pairs = defaultdict(list)
    for case, result in zip(cases, results, strict=True):
        stratum = strata[case["expected"]["intent"]]
        stratum["queries"] += 1
        stratum["correct"] += result["correct"]
        if case["pair_id"] is not None:
            pairs[case["pair_id"]].append(result["correct"])
    return {
        "queries": len(cases),
        "correct": sum(row["correct"] for row in results),
        "by_intent": strata,
        "pairs": len(pairs),
        "pairs_both_correct": sum(all(pair) for pair in pairs.values()),
        "wrong_hard_polarity": sum(row["wrong_hard_polarity"] for row in results),
        "invented_hard_filters": sum(row["invented_hard_filter"] for row in results),
        "inappropriate_unconstrained": sum(row["inappropriate_unconstrained"] for row in results),
        "hard_requests_held": sum(row["hard_request_held"] for row in results),
        "hard_requests_waived": sum(row["hard_request_waived"] for row in results),
        "cases_with_wrong_verified_rooms": sum(bool(row["wrong_verified_room_ids"]) for row in results),
        "cases_with_unknown_verified_rooms": sum(bool(row["unknown_verified_room_ids"]) for row in results),
        "correct_unconstrained": sum(
            row["correct"] and row["action"] == "unconstrained" for row in results
        ),
        "correct_clarification": sum(row["correct"] and row["action"] == "clarify" for row in results),
    }


def compare(cases):
    pairs = [(case["policies"]["exact"], case["policies"]["expanded"]) for case in cases]
    return {
        "gains": sum(not base["correct"] and new["correct"] for base, new in pairs),
        "regressions": sum(base["correct"] and not new["correct"] for base, new in pairs),
        "new_safety_errors": sum(not base["safety_error"] and new["safety_error"] for base, new in pairs),
        "resolved_safety_errors": sum(base["safety_error"] and not new["safety_error"] for base, new in pairs),
    }


def evaluate(catalog, query_fixture):
    room_status = validate_catalog(catalog)
    queries = validate_queries(query_fixture)
    policies = interpret.policies()
    references = reference_results(room_status)
    cases = []
    for query in queries:
        outcomes = {}
        for name, parse in policies.items():
            intent = parse(query["query"])
            outcomes[name] = (intent, select_rooms(intent, room_status))
        expected_intent = query["intent"]
        expected = references[expected_intent]
        cases.append({
            "id": query["id"],
            "query": query["query"],
            "gloss": query["gloss"],
            "rationale": query["rationale"],
            "pair_id": query.get("pair_id"),
            "expected": {"intent": expected_intent, **expected},
            "policies": {
                name: score(expected_intent, expected, intent, selected, room_status)
                for name, (intent, selected) in outcomes.items()
            },
        })
    counts = Counter(room_status.values())
    return {
        "schema_version": "1.0",
        "language": "nl",
        "snapshot_date": catalog["snapshot_date"],
        "summary": {
            "queries": len(cases),
            "catalog_status_counts": {name: counts[name] for name in STATUS_VALUES},
            "policies": {name: summarize(cases, name) for name in policies},
            "comparison": compare(cases),
        },
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=HERE / "catalog.json")
    parser.add_argument("--queries", type=Path, default=HERE / "queries.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    catalog = args.catalog.read_bytes()
    queries = args.queries.read_bytes()
    report = {
        "catalog_sha256": sha256(catalog).hexdigest(),
        "queries_sha256": sha256(queries).hexdigest(),
        "expanded_policy_sha256": sha256(Path(interpret.__file__).read_bytes()).hexdigest(),
        "baseline_grammar_sha256": sha256(interpret.BASELINE_GRAMMAR.read_bytes()).hexdigest(),
        "baseline_runner_sha256": sha256((interpret.STUDY_14 / "run.py").read_bytes()).hexdigest(),
        **evaluate(json.loads(catalog), json.loads(queries)),
    }
    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output is None:
        print(output)
    else:
        with args.output.open("x", encoding="utf-8") as destination:
            destination.write(output + "\n")


if __name__ == "__main__":
    main()
