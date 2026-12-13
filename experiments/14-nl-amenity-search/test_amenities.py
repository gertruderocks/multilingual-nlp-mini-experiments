"""Regression checks using independently constructed Dutch examples."""

import unittest
from copy import deepcopy

from run import build_parser, evaluate, parse_query


GRAMMAR = {
    "schema_version": "1.0",
    "language": "nl",
    "prefixes": ["", "ik zoek"],
    "phrases": {
        "balcony": {
            "yes": ["een kamer met balkon"],
            "no": ["een kamer zonder balkon"],
        },
    },
}


def listing(listing_id, group, name, text, status):
    return {
        "id": listing_id,
        "group": group,
        "name": name,
        "text": text,
        "amenities": {"balcony": status},
    }


def search_case(case_id, group, query, value, listing_ids, pair_id=None):
    case = {
        "id": case_id,
        "group": group,
        "query": query,
        "expected": {
            "action": "search",
            "amenity": "balcony",
            "value": value,
            "listing_ids": listing_ids,
        },
        "gloss": "Search for a room with the stated balcony requirement",
    }
    if pair_id is not None:
        case["pair_id"] = pair_id
    return case


def clarification_case(case_id, query):
    return {
        "id": case_id,
        "group": "balcony",
        "query": query,
        "expected": {"action": "clarify", "listing_ids": []},
        "gloss": "The supported balcony grammar cannot express this request",
    }


def example():
    return {
        "schema_version": "1.0",
        "language": "nl",
        "dataset": {"description": "Synthetic regression examples"},
        "listings": [
            listing("has", "balcony", "Logeerhuis Noord", "Een kamer met balkon.", "yes"),
            listing("lacks", "balcony", "Logeerhuis Oost", "Een kamer zonder balkon.", "no"),
            listing(
                "undocumented", "balcony", "Logeerhuis Zuid", "Informatie over een balkon is op aanvraag.", "unknown"
            ),
            listing(
                "unverified", "unknown_only", "Logeerhuis West", "Balkongegevens zijn onbekend.", "unknown"
            ),
        ],
        "queries": [
            search_case("with", "balcony", "Een kamer met balkon", "yes", ["has"], "balance"),
            search_case("without", "balcony", "Een kamer zonder balkon", "no", ["lacks"], "balance"),
            search_case("empty", "unknown_only", "Ik zoek een kamer zonder balkon", "no", []),
            clarification_case("compound", "Een kamer zonder balkon en met airco"),
            clarification_case("waiver", "Een balkon is niet nodig"),
        ],
    }


def by_case(report):
    return {case["id"]: case for case in report["cases"]}


class DutchAmenityRegressionTests(unittest.TestCase):
    def test_parser_distinguishes_explicit_inclusion_and_exclusion(self):
        parser = build_parser(GRAMMAR)
        self.assertEqual(parse_query("  IK ZOEK   EEN KAMER MET BALKON?  ", parser), ("balcony", "yes"))
        self.assertEqual(parse_query("Een kamer zonder balkon.", parser), ("balcony", "no"))

    def test_parser_rejects_extra_qualifiers_and_waived_requirements(self):
        parser = build_parser(GRAMMAR)
        for query in (
            "Een kamer zonder balkon en met airco",
            "Een kamer met balkon op de begane grond",
            "Een balkon is niet nodig",
        ):
            with self.subTest(query=query):
                self.assertIsNone(parse_query(query, parser))

    def test_exact_filter_returns_opposite_verified_listings_for_matched_pair(self):
        report = evaluate(example(), GRAMMAR)
        cases = by_case(report)
        for case_id, listing_id, status in (("with", "has", "yes"), ("without", "lacks", "no")):
            with self.subTest(case=case_id):
                result = cases[case_id]["policies"]["known_only"]
                self.assertTrue(cases[case_id]["parser_correct"])
                self.assertEqual(result["action"], "search")
                self.assertEqual(
                    [(hit["listing_id"], hit["status"]) for hit in result["top3"]], [(listing_id, status)]
                )
                self.assertTrue(result["correct"])
        self.assertEqual(report["summary"]["policies"]["known_only"]["pairs_both_correct"], 1)
        self.assertEqual(report["summary"]["policies"]["known_only"]["pairs_both_top1_eligible"], 1)

    def test_unknown_inventory_is_neither_a_negative_match_nor_a_fallback(self):
        cases = by_case(evaluate(example(), GRAMMAR))
        lexical = cases["empty"]["policies"]["lexical"]
        filtered = cases["empty"]["policies"]["known_only"]
        self.assertEqual(lexical["top3"][0]["status"], "unknown")
        self.assertEqual(filtered["action"], "no_verified_match")
        self.assertEqual(filtered["top3"], [])
        self.assertTrue(filtered["correct"])

    def test_unsupported_requests_get_no_results_from_filtered_policy(self):
        cases = by_case(evaluate(example(), GRAMMAR))
        for case_id in ("compound", "waiver"):
            with self.subTest(case=case_id):
                self.assertIsNone(cases[case_id]["parsed_intent"])
                result = cases[case_id]["policies"]["known_only"]
                self.assertEqual(result["action"], "clarify")
                self.assertEqual(result["top3"], [])
                self.assertTrue(result["correct"])

    def test_gold_intent_affects_scoring_without_changing_returned_listings(self):
        fixture = example()
        original = by_case(evaluate(fixture, GRAMMAR))["without"]
        revised = deepcopy(fixture)
        revised_cases = {case["id"]: case for case in revised["queries"]}
        with_balcony = revised_cases["with"]
        without_balcony = revised_cases["without"]
        with_balcony["expected"], without_balcony["expected"] = without_balcony["expected"], with_balcony["expected"]
        adjusted = by_case(evaluate(revised, GRAMMAR))["without"]

        self.assertEqual(original["parsed_intent"], adjusted["parsed_intent"])
        self.assertFalse(adjusted["parser_correct"])
        for name in ("lexical", "known_only"):
            with self.subTest(policy=name):
                before = original["policies"][name]
                after = adjusted["policies"][name]
                self.assertEqual(before["action"], after["action"])
                self.assertEqual(before["top3"], after["top3"])


if __name__ == "__main__":
    unittest.main()
