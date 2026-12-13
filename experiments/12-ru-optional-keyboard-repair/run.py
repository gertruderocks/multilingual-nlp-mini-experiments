"""Run the frozen Study 12 evaluation or inspect a single search interaction."""

import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from optional_repair import OptionalRepairSearch, POLICIES
from retrieve import check_scoring, corrupt_query, keyed, read, write


STUDY = Path(__file__).resolve().parent
FIXTURE = STUDY / "queries.json"
STUDY_11_QUERIES = STUDY.parent / "11-ru-calc-keyboard-repair" / "queries.json"
CONTROL_GROUPS = ("literal_control", "clean_control", "unsupported_control")
CASE_COUNTS = {"damaged": 12, "literal_control": 6, "clean_control": 4, "unsupported_control": 2}


def target_rank(ranking: dict, doc_id: str | None) -> int | None:
    for position, hit in enumerate(ranking["top_3"], 1):
        if hit["doc_id"] == doc_id:
            return position
    return None


def evaluate_case(engine: OptionalRepairSearch, case: dict) -> dict:
    query = case["query"]
    typed = query
    corruption = None
    if case["group"] == "damaged":
        typed, corruption = corrupt_query(query, case["corrupt_token"])
    target = case.get("target_doc_id")
    original = engine.search(typed, literal_mode=True)
    original_target_rank = target_rank(original.ranking, target)
    arms = {}
    for policy in POLICIES:
        offered = engine.search(typed, policy)
        dismissed = engine.dismiss(offered)
        literal = engine.search(typed, policy, literal_mode=True)
        suggestion = offered.suggestion
        accepted = None
        accepted_correctly = True
        if suggestion is not None:
            accepted = engine.accept(offered)
            accepted_correctly = accepted == engine.search(suggestion.query, literal_mode=True)
        final_ranking = accepted.ranking if accepted is not None else original.ranking
        arms[policy] = {
            "suggestion": asdict(suggestion) if suggestion is not None else None,
            "exact_correction_offered": corruption is not None and suggestion is not None
            and suggestion.query == query,
            "accepted": asdict(accepted) if accepted is not None else None,
            "target_rank_if_accepted": target_rank(final_ranking, target),
            "checks": {
                "initial_query_and_ranking_preserved": offered.query == typed
                and offered.ranking == original.ranking,
                "dismissal_preserves_query_and_ranking": dismissed == original,
                "accepted_view_matches_literal_search_of_offer": accepted_correctly,
                "literal_mode_preserves_query_ranking_and_suppresses_offer": literal == original,
            },
        }
    intended_target_rank = None
    if corruption is not None:
        intended = engine.search(query, literal_mode=True)
        intended_target_rank = target_rank(intended.ranking, target)
    return {
        "case_id": case["id"],
        "group": case["group"],
        "typed_query": typed,
        "corruption": corruption,
        "target_doc_id": target,
        "original_ranking": original.ranking,
        "original_target_rank": original_target_rank,
        "intended_target_rank": intended_target_rank,
        "policies": arms,
    }


def in_top_three(row: dict, policy: str) -> bool:
    return row["policies"][policy]["target_rank_if_accepted"] is not None


def summarize(rows: list[dict], policy: str) -> dict:
    damaged = [row for row in rows if row["group"] == "damaged"]
    damage_results = [row["policies"][policy] for row in damaged]
    wrong_corrections = sum(
        arm["suggestion"] is not None and not arm["exact_correction_offered"] for arm in damage_results
    )
    false_offers = {
        group: [
            row["case_id"] for row in rows
            if row["group"] == group and row["policies"][policy]["suggestion"] is not None
        ]
        for group in CONTROL_GROUPS
    }
    paired = Counter(
        int(in_top_three(row, policy)) - int(in_top_three(row, "zero_results"))
        for row in damaged
    )
    state_failures = {
        row["case_id"]: [name for name, passed in row["policies"][policy]["checks"].items() if not passed]
        for row in rows if not all(row["policies"][policy]["checks"].values())
    }
    gate = {
        "net_gain_over_empty_results": paired[1] > paired[-1],
        "zero_false_offers_on_unchanged_controls": not any(false_offers.values()),
        "zero_state_failures": not state_failures,
    }
    return {
        "exact_correction_offers": sum(arm["exact_correction_offered"] for arm in damage_results),
        "wrong_correction_offers": wrong_corrections,
        "damaged_cases_without_offer": sum(arm["suggestion"] is None for arm in damage_results),
        "known_guide_at_1_if_accepted": sum(arm["target_rank_if_accepted"] == 1 for arm in damage_results),
        "known_guide_at_3_if_accepted": sum(in_top_three(row, policy) for row in damaged),
        "paired_at_3_vs_empty_results": {"gains": paired[1], "ties": paired[0], "losses": paired[-1]},
        "false_offers_by_control_group": false_offers,
        "state_failures": state_failures,
        "broader_trial_gate": {"passed": all(gate.values()), "checks": gate},
    }


def evaluate(engine: OptionalRepairSearch, corpus_sha: str) -> dict:
    fixture_bytes = FIXTURE.read_bytes()
    fixture = json.loads(fixture_bytes)
    if corpus_sha != fixture["corpus_sha256"]:
        raise ValueError("Corpus does not match the frozen Study 12 corpus")
    cases = list(keyed(fixture["cases"], "id").values())
    if Counter(case["group"] for case in cases) != CASE_COUNTS:
        raise ValueError("Unexpected case counts in the Study 12 fixture")
    targets = {case["target_doc_id"] for case in cases if "target_doc_id" in case}
    if not targets <= set(engine.doc_ids):
        raise ValueError("The corpus is missing a frozen source guide")
    rows = [evaluate_case(engine, case) for case in cases]
    damaged = [row for row in rows if row["group"] == "damaged"]
    return {
        "input_sha256": {"corpus": corpus_sha, "queries": sha256(fixture_bytes).hexdigest()},
        "case_counts": CASE_COUNTS,
        "literal_known_guide_at_3": sum(row["original_target_rank"] is not None for row in damaged),
        "intended_query_known_guide_at_3": sum(row["intended_target_rank"] is not None for row in damaged),
        "policies": {policy: summarize(rows, policy) for policy in POLICIES},
        "cases": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("evaluate")
    run.add_argument("--output", type=Path, required=True)
    search = commands.add_parser("search")
    search.add_argument("query")
    search.add_argument("--policy", choices=POLICIES, default="missing_token")
    search.add_argument("--literal-mode", action="store_true")
    search.add_argument("--action", choices=("keep", "accept", "dismiss"), default="keep")
    args = parser.parse_args()

    check_scoring()
    corpus = args.corpus.read_bytes()
    engine = OptionalRepairSearch(json.loads(corpus), read(STUDY_11_QUERIES)["protected_tokens"])
    if args.command == "evaluate":
        write(args.output, evaluate(engine, sha256(corpus).hexdigest()))
    else:
        view = engine.search(args.query, args.policy, literal_mode=args.literal_mode)
        if args.action == "accept":
            if view.suggestion is None:
                parser.error("The query has no suggestion to accept")
            view = engine.accept(view)
        elif args.action == "dismiss":
            view = engine.dismiss(view)
        print(json.dumps(asdict(view), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
