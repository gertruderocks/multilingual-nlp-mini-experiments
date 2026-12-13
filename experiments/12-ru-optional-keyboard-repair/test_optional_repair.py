"""Offline regression checks using original, synthetic help pages."""

import unittest

from optional_repair import OptionalRepairSearch


DOCUMENTS = [
    {
        "id": "csv_import",
        "title": "Импорт из CSV",
        "text": "Для импорта откройте файл. Выберите импорт.",
    },
    {
        "id": "csv_format",
        "title": "Формат CSV",
        "text": "CSV таблица. CSV формат.",
    },
    {
        "id": "code_lookup",
        "title": "Код и артикул",
        "text": "Код находится справа. Артикул находится внизу.",
    },
]


class OptionalRepairRegressionTests(unittest.TestCase):
    def setUp(self):
        self.search = OptionalRepairSearch(DOCUMENTS, protected_tokens=["CSV"])

    def test_offer_and_dismiss_preserve_the_typed_query_and_full_ranking(self):
        query = "  CSV\tBVGJHN ? "
        original = self.search.search(query, literal_mode=True)
        offered = self.search.search(query, "missing_token")

        self.assertEqual(offered.query, query)
        self.assertEqual(offered.ranking, original.ranking)
        self.assertTrue(original.ranking["top_3"])
        self.assertIsNotNone(offered.suggestion)
        self.assertEqual(offered.suggestion.query, "  CSV\tимпорт ? ")

        dismissed = self.search.dismiss(offered)
        self.assertEqual(dismissed, original)
        self.assertIsNotNone(offered.suggestion)

    def test_explicit_acceptance_only_changes_to_the_offered_query(self):
        offered = self.search.search("CSV bvgjhn", "missing_token")
        self.assertIsNotNone(offered.suggestion)
        self.assertEqual(offered.suggestion.original_token, "bvgjhn")
        self.assertEqual(offered.suggestion.replacement_token, "импорт")
        self.assertEqual(offered.ranking["top_3"][0]["doc_id"], "csv_format")

        accepted = self.search.accept(offered)
        expected = self.search.search("CSV импорт", literal_mode=True)
        self.assertEqual(accepted, expected)
        self.assertEqual(accepted.ranking["top_3"][0]["doc_id"], "csv_import")
        self.assertEqual(offered.query, "CSV bvgjhn")
        self.assertEqual(offered.ranking, self.search.search("CSV bvgjhn", literal_mode=True).ranking)

    def test_zero_result_policy_requires_an_empty_initial_ranking(self):
        nonempty = self.search.search("CSV bvgjhn", "zero_results")
        empty = self.search.search("bvgjhn", "zero_results")

        self.assertGreater(nonempty.ranking["match_count"], 0)
        self.assertIsNone(nonempty.suggestion)
        self.assertEqual(empty.ranking["match_count"], 0)
        self.assertIsNotNone(empty.suggestion)
        self.assertEqual(empty.suggestion.query, "импорт")

    def test_guard_protects_explicit_code_lookups_using_the_same_key_sequence(self):
        task = self.search.search("CSV bvgjhn", "guarded")
        self.assertIsNotNone(task.suggestion)
        for query in ("КОД bvgjhn", "артикул bvgjhn"):
            with self.subTest(query=query):
                broad = self.search.search(query, "missing_token")
                guarded = self.search.search(query, "guarded")
                self.assertIsNotNone(broad.suggestion)
                self.assertEqual(guarded.query, query)
                self.assertEqual(guarded.ranking, broad.ranking)
                self.assertIsNone(guarded.suggestion)

    def test_literal_mode_rejects_an_offer_under_all_three_policies(self):
        for policy in ("zero_results", "missing_token", "guarded"):
            with self.subTest(policy=policy):
                self.assertIsNotNone(self.search.search("bvgjhn", policy).suggestion)
                view = self.search.search("bvgjhn", policy, literal_mode=True)
                self.assertEqual(view.query, "bvgjhn")
                self.assertEqual(view.ranking["match_count"], 0)
                self.assertIsNone(view.suggestion)

    def test_at_most_one_distinct_candidate_and_no_protected_token(self):
        two_candidates = self.search.search("bvgjhn rjl")
        absent_candidate = self.search.search("zzz")
        protected = OptionalRepairSearch(DOCUMENTS, protected_tokens=["BVGJHN"]).search("bvgjhn")

        for view in (two_candidates, absent_candidate, protected):
            with self.subTest(query=view.query):
                self.assertIsNone(view.suggestion)
                self.assertEqual(self.search.dismiss(view), view)
                with self.assertRaises(ValueError):
                    self.search.accept(view)

    def test_offer_preserves_unrelated_decomposed_text(self):
        query = "  te\u0301st bvgjhn"
        offered = self.search.search(query)

        self.assertEqual(offered.query, query)
        self.assertIsNotNone(offered.suggestion)
        self.assertEqual(offered.suggestion.query, "  te\u0301st импорт")


if __name__ == "__main__":
    unittest.main()
