"""Exercise the parser and evidence contract on small independent examples."""

import unittest
from unittest.mock import patch

from interpret import policies
from run import bathroom_status, evaluate, select_rooms


class EvidenceTests(unittest.TestCase):
    def test_combined_status_requires_evidence_for_both_fixtures(self):
        for labels, expected in (
            (("private", "private"), "yes"),
            (("shared", "private"), "no"),
            (("unknown", "shared"), "no"),
            (("private", "unknown"), "unknown"),
        ):
            with self.subTest(labels=labels):
                self.assertEqual(bathroom_status(*labels), expected)

    def test_hard_exclusion_accepts_known_no_and_waiver_certifies_nothing(self):
        inventory = {"private": "yes", "mixed": "no", "unspecified": "unknown"}
        excluded = select_rooms("exclude", inventory)
        self.assertEqual(excluded["verified_room_ids"], ["mixed"])
        self.assertEqual(excluded["shown_room_ids"], ["mixed"])

        waived = select_rooms("waive", inventory)
        self.assertEqual(waived["action"], "unconstrained")
        self.assertCountEqual(waived["shown_room_ids"], inventory)
        self.assertEqual(waived["verified_room_ids"], [])

    def test_waiver_differs_from_exclusion_and_partial_request(self):
        parser = policies()
        for query, expected in (
            ("Kamer zonder eigen badkamer.", ("exclude", "exclude")),
            ("Een gedeelde badkamer mag ook.", ("hold", "waive")),
            ("Ik wil een eigen badkamer om de hoek.", ("hold", "hold")),
        ):
            with self.subTest(query=query):
                self.assertEqual(tuple(parse(query) for parse in parser.values()), expected)

    def test_reference_catches_an_incorrect_runtime_filter(self):
        catalog = {
            "schema_version": "1.0",
            "snapshot_date": "2026-12-13",
            "criterion": "Private toilet and shower",
            "rooms": [
                {
                    "id": "private",
                    "property": "Test property",
                    "room_type": "Twin",
                    "url": "https://example.test/rooms/twin",
                    "toilet": "private",
                    "shower": "private",
                    "status": "yes",
                    "evidence_note": "Both fixtures are private.",
                },
            ],
        }
        queries = {
            "schema_version": "1.0",
            "language": "nl",
            "queries": [
                {
                    "id": "synthetic",
                    "query": "Kamer met eigen badkamer.",
                    "intent": "require",
                    "gloss": "Room with a private bathroom.",
                    "rationale": "The request names verified private facilities.",
                },
            ],
        }
        wrong_result = {"action": "no_verified_match", "shown_room_ids": [], "verified_room_ids": []}
        with patch("run.select_rooms", return_value=wrong_result):
            case = evaluate(catalog, queries)["cases"][0]
        self.assertEqual(case["expected"]["verified_room_ids"], ["private"])
        self.assertFalse(case["policies"]["exact"]["correct"])


if __name__ == "__main__":
    unittest.main()
