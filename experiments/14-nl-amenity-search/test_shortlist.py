"""Regression checks for the post-pilot candidate cutoff audit."""

import unittest

from audit_shortlist import evaluate_shortlists
from test_amenities import GRAMMAR, by_case, listing, search_case


def audit_example():
    listings = [
        listing("a-unknown", "mixed", "Logeerhuis", "Kamer met balkon.", "unknown"),
        listing("b-with", "mixed", "Logeerhuis", "Kamer met balkon.", "yes"),
        listing("c-without", "mixed", "Logeerhuis", "Kamer met balkon.", "no"),
        listing("u1", "unknown_only", "Logeerhuis", "Informatie over het balkon ontbreekt.", "unknown"),
        listing("u2", "unknown_only", "Logeerhuis", "Informatie over het balkon ontbreekt.", "unknown"),
    ]
    queries = [
        search_case("with", "mixed", "Een kamer met balkon", "yes", ["b-with"], "balance"),
        search_case("without", "mixed", "Een kamer zonder balkon", "no", ["c-without"], "balance"),
        search_case("empty", "unknown_only", "Een kamer met balkon", "yes", []),
        search_case("paraphrase", "mixed", "Ik wil graag een balkon", "yes", ["b-with"]),
    ]
    for query in queries:
        query["slice"] = "clear_paraphrase" if query["id"] == "paraphrase" else "supported"
    return {"schema_version": "1.0", "language": "nl", "listings": listings, "queries": queries}


class ShortlistAuditTests(unittest.TestCase):
    def test_cutoff_can_hide_a_verified_match_and_break_the_pair(self):
        report = evaluate_shortlists(audit_example(), GRAMMAR)
        cases = by_case(report)
        losing_policy = cases["without"]["policies"]["top_2"]
        self.assertEqual(losing_policy["action"], "empty_in_shortlist")
        self.assertTrue(losing_policy["false_empty"])
        self.assertEqual(losing_policy["listing_ids"], [])
        self.assertEqual(cases["without"]["policies"]["full_cohort"]["listing_ids"], ["c-without"])
        self.assertNotIn("paraphrase", cases)
        metrics = report["summary"]["policies"]
        self.assertEqual(metrics["top_2"]["pairs_both_top1_eligible"], 0)
        self.assertEqual(metrics["top_2"]["eligible_slots_retained"], 1)
        self.assertEqual(metrics["full_cohort"]["pairs_both_top1_eligible"], 1)
        self.assertEqual(metrics["full_cohort"]["eligible_slots_retained"], 2)

    def test_only_an_exhaustive_empty_shortlist_can_verify_no_match(self):
        report = evaluate_shortlists(audit_example(), GRAMMAR)
        policies = by_case(report)["empty"]["policies"]
        self.assertEqual(policies["top_1"]["action"], "empty_in_shortlist")
        self.assertFalse(policies["top_1"]["false_empty"])
        self.assertEqual(policies["top_2"]["action"], "no_verified_match")
        self.assertEqual(policies["full_cohort"]["action"], "no_verified_match")
        self.assertEqual(report["summary"]["queries_without_verified_matches"], 1)
        self.assertEqual(report["summary"]["policies"]["top_1"]["correct_exhaustive_empty"], 0)
        self.assertEqual(report["summary"]["policies"]["top_2"]["correct_exhaustive_empty"], 1)


if __name__ == "__main__":
    unittest.main()
