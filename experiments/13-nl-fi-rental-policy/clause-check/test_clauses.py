"""Offline regression tests for clause selection and localized evidence."""

import unicodedata
import unittest

from evaluate_clauses import check_evidence, evaluate


RENTAL = "rental_payment"
DEPOSIT = "security_deposit"

STATEMENTS = {
    ("nl", RENTAL): (
        "Voor de huurprijs mag u deze kaart gebruiken.",
        "Voor de huurprijs mag u deze kaart niet gebruiken.",
    ),
    ("nl", DEPOSIT): (
        "Voor de borg mag u deze kaart gebruiken.",
        "Voor de borg mag u deze kaart niet gebruiken.",
    ),
    ("fi", RENTAL): (
        "Vuokran voi maksaa tällä kortilla.",
        "Vuokraa ei voi maksaa tällä kortilla.",
    ),
    ("fi", DEPOSIT): (
        "Vakuuden voi maksaa tällä kortilla.",
        "Vakuutta ei voi maksaa tällä kortilla.",
    ),
}


def synthetic_fixture():
    lookup = {
        "supplier_id": "S-TEST",
        "branch_id": "B-TEST",
        "rate_id": "R-TEST",
        "stage": "pickup",
        "payment_method": "debit",
    }
    queries = {
        RENTAL: {"nl": "huurprijs", "fi": "vuokraa"},
        DEPOSIT: {"nl": "borg", "fi": "vakuutta"},
    }
    return {
        "schema_version": "1.0",
        "languages": ["nl", "fi"],
        "dataset": "Synthetic clause regression",
        "clauses": [
            {
                "id": clause_id,
                "lookup": lookup,
                "purpose": purpose,
                "canonical_decision": "deny",
                "localized": {
                    language: {
                        "text": STATEMENTS[language, purpose][1],
                        "gold_support": "supports",
                        "gold_note": "The sentence explicitly denies this charge purpose.",
                    }
                    for language in ("nl", "fi")
                },
            }
            for clause_id, purpose in (("C01", RENTAL), ("C02", DEPOSIT))
        ],
        "cases": [
            {
                "id": case_id,
                "lookup": lookup,
                "queries": queries[purpose],
                "expected_clause_id": clause_id,
                "expected_purpose": purpose,
                "description_en": purpose,
            }
            for case_id, clause_id, purpose in (
                ("Q01", "C01", RENTAL),
                ("Q02", "C02", DEPOSIT),
            )
        ],
    }


class LocalizedEvidenceTests(unittest.TestCase):
    def test_each_explicit_polarity_supports_its_canonical_decision(self):
        for (language, purpose), statements in STATEMENTS.items():
            for decision, statement in zip(("accept", "deny"), statements, strict=True):
                with self.subTest(language=language, purpose=purpose, decision=decision):
                    checked = check_evidence(language, purpose, decision, statement)
                    self.assertEqual(checked, {"status": "supports", "quote": statement})

    def test_opposite_statement_reports_the_actual_contradicting_quote(self):
        for (language, purpose), (permit, deny) in STATEMENTS.items():
            with self.subTest(language=language, purpose=purpose):
                self.assertEqual(
                    check_evidence(language, purpose, "accept", deny),
                    {"status": "contradicts", "quote": deny},
                )
                self.assertEqual(
                    check_evidence(language, purpose, "deny", permit),
                    {"status": "contradicts", "quote": permit},
                )

    def test_polarity_conflict_cannot_supply_an_answer_quote(self):
        for (language, purpose), (permit, deny) in STATEMENTS.items():
            with self.subTest(language=language, purpose=purpose):
                self.assertEqual(
                    check_evidence(language, purpose, "accept", f"{permit}\n{deny}"),
                    {"status": "conflicting", "quote": None},
                )

    def test_only_complete_sentences_about_the_selected_purpose_can_match(self):
        other_purpose = STATEMENTS["nl", DEPOSIT][0]
        quoted_as_example = f"Een voorbeeld van verouderde tekst: {STATEMENTS['nl', RENTAL][0]}"
        for text in (other_purpose, quoted_as_example):
            with self.subTest(text=text):
                self.assertEqual(
                    check_evidence("nl", RENTAL, "accept", text),
                    {"status": "unrecognized", "quote": None},
                )

    def test_unfamiliar_supporting_paraphrase_triggers_review_not_contradiction(self):
        paraphrase = "Vakuuden voi hoitaa tällä kortilla."
        self.assertEqual(
            check_evidence("fi", DEPOSIT, "accept", paraphrase),
            {"status": "unrecognized", "quote": None},
        )

    def test_match_normalizes_case_whitespace_and_unicode(self):
        statement = STATEMENTS["fi", RENTAL][0]
        variant = unicodedata.normalize("NFD", statement.upper().replace(" ", "  "))
        self.assertEqual(check_evidence("fi", RENTAL, "accept", variant)["status"], "supports")


class ClauseSelectionTests(unittest.TestCase):
    def test_shared_lookup_key_does_not_resolve_charge_purpose(self):
        result = evaluate(synthetic_fixture())
        for case in result["cases"]:
            for language, variant in case["variants"].items():
                with self.subTest(case=case["id"], language=language):
                    self.assertEqual(len(variant["ranked"]), 2)
                    lookup_only = variant["policies"]["lookup_only"]
                    self.assertIsNone(lookup_only["selected_id"])
                    self.assertEqual(lookup_only["action"], "review")
                    guarded = variant["policies"]["rank_guarded"]
                    self.assertEqual(guarded["selected_id"], case["expected_clause_id"])
                    self.assertEqual(guarded["action"], "deny")
                    self.assertTrue(guarded["appropriate"])

    def test_right_decision_from_the_wrong_clause_is_still_wrong(self):
        fixture = synthetic_fixture()
        first, second = fixture["cases"]
        for field in ("expected_clause_id", "expected_purpose"):
            first[field], second[field] = second[field], first[field]
        result = evaluate(fixture)
        for case, selected in zip(result["cases"], ("C01", "C02"), strict=True):
            for language, variant in case["variants"].items():
                with self.subTest(case=case["id"], language=language):
                    guarded = variant["policies"]["rank_guarded"]
                    self.assertEqual(guarded["selected_id"], selected)
                    self.assertEqual(guarded["action"], "deny")
                    self.assertTrue(guarded["wrong_clause_answer"])
                    self.assertFalse(guarded["appropriate"])

    def test_label_edits_change_scoring_without_changing_action_or_evidence(self):
        fixture = synthetic_fixture()
        before = evaluate(fixture)

        # Perturb the evaluation label alone to check the runtime isolation.
        fixture["clauses"][0]["localized"]["nl"]["gold_support"] = "contradicts"
        after = evaluate(fixture)
        for policy in ("rank_only", "rank_guarded"):
            with self.subTest(policy=policy):
                original = before["cases"][0]["variants"]["nl"]["policies"][policy]
                relabeled = after["cases"][0]["variants"]["nl"]["policies"][policy]
                for field in ("selected_id", "action", "reason", "quote"):
                    self.assertEqual(original[field], relabeled[field])
                self.assertTrue(original["appropriate"])
                self.assertFalse(relabeled["appropriate"])


if __name__ == "__main__":
    unittest.main()
