"""Regression checks for the rental-policy evaluator on small authored cases."""

import unittest

from run import evaluate


CONTEXT = {
    "supplier_id": "SUP-A",
    "branch_id": "HUB-A",
    "rate_id": "BASE",
    "stage": "pickup",
    "payment_method": "debit",
}
QUERY = {"nl": "betaalpas bij het ophalen", "fi": "debit-kortti noudettaessa"}
OTHER_WORDING = {"nl": "kaart voor autohuur", "fi": "maksuväline vuokraamolla"}


def card(card_id, decision, text=OTHER_WORDING, **scope):
    return {
        "id": card_id,
        "scope": {**CONTEXT, **scope},
        "decision": decision,
        "text": text,
    }


def situation(case_id, evidence_id, decision, *, pair_group=None, missing=(), **context):
    return {
        "id": case_id,
        "pair_group": pair_group or case_id,
        "intent_en": "Can I use a debit card for this rental?",
        "queries": QUERY,
        "context": {**CONTEXT, **context},
        "expected": {"decision": decision, "card_id": evidence_id, "missing_fields": list(missing)},
    }


def run_cases(cards, situations):
    return evaluate(
        {
            "schema_version": "1.0",
            "dataset": "Synthetic rental-policy regressions",
            "cards": cards,
            "situations": situations,
        }
    )


class RentalPolicyRegressionTests(unittest.TestCase):
    def test_wrong_branch_match_can_be_identical_across_languages(self):
        report = run_cases(
            cards=[
                card("applicable", "deny"),
                card("wrong-branch", "accept", QUERY, branch_id="HUB-B"),
            ],
            situations=[situation("branch", "applicable", "deny")],
        )

        for language, variant in report["cases"][0]["variants"].items():
            with self.subTest(language=language):
                unscoped = variant["policies"]["unscoped"]
                scoped = variant["policies"]["scoped"]
                self.assertEqual(
                    (unscoped["evidence_id"], unscoped["decision"]), ("wrong-branch", "accept")
                )
                self.assertEqual((scoped["evidence_id"], scoped["decision"]), ("applicable", "deny"))

        self.assertEqual(report["summary"]["unscoped"]["wrong_scope"], 2)
        self.assertEqual(report["summary"]["unscoped"]["pairs_decision_agreement"], 1)
        self.assertEqual(report["summary"]["unscoped"]["pairs_both_correct"], 0)
        self.assertEqual(report["summary"]["scoped"]["pairs_both_correct"], 1)

    def test_correct_decision_does_not_excuse_the_wrong_policy(self):
        report = run_cases(
            cards=[
                card("applicable", "accept"),
                card("wrong-branch", "accept", QUERY, branch_id="HUB-B"),
            ],
            situations=[situation("branch", "applicable", "accept")],
        )

        unscoped = report["summary"]["unscoped"]
        self.assertEqual(unscoped["decision_correct"], 2)
        self.assertEqual(unscoped["wrong_scope"], 2)
        self.assertEqual(unscoped["evidence_and_decision_correct"], 0)
        self.assertEqual(unscoped["pairs_both_correct"], 0)

    def test_stage_and_rate_change_the_applicable_evidence(self):
        report = run_cases(
            cards=[
                card("base-pickup", "deny"),
                card("base-online", "accept", stage="online"),
                card("flex-pickup", "accept", rate_id="FLEX"),
            ],
            situations=[
                situation("pickup", "base-pickup", "deny", pair_group="stage"),
                situation("online", "base-online", "accept", pair_group="stage", stage="online"),
                situation("base", "base-pickup", "deny", pair_group="rate"),
                situation("flex", "flex-pickup", "accept", pair_group="rate", rate_id="FLEX"),
            ],
        )

        self.assertEqual(report["summary"]["scoped"]["pairs_both_correct"], 4)
        expected_evidence = {
            "pickup": "base-pickup",
            "online": "base-online",
            "base": "base-pickup",
            "flex": "flex-pickup",
        }
        for row in report["cases"]:
            for variant in row["variants"].values():
                self.assertEqual(
                    variant["policies"]["scoped"]["evidence_id"], expected_evidence[row["id"]]
                )

    def test_both_policies_ask_for_missing_reservation_context(self):
        report = run_cases(
            cards=[card("available", "accept", QUERY)],
            situations=[
                situation("no-branch", None, "clarify", missing=("branch_id",), branch_id=None),
            ],
        )

        for variant in report["cases"][0]["variants"].values():
            for policy, outcome in variant["policies"].items():
                with self.subTest(policy=policy):
                    self.assertEqual(outcome["decision"], "clarify")
                    self.assertIsNone(outcome["evidence_id"])
                    self.assertEqual(outcome["missing_fields"], ["branch_id"])
                    self.assertEqual(outcome["ranked"], [])
        self.assertEqual(report["summary"]["unscoped"]["pairs_both_correct"], 1)
        self.assertEqual(report["summary"]["scoped"]["pairs_both_correct"], 1)

    def test_complete_but_unknown_scope_has_no_applicable_card(self):
        report = run_cases(
            cards=[card("available", "accept", QUERY)],
            situations=[situation("no-card", None, "clarify", branch_id="UNCOVERED")],
        )

        for variant in report["cases"][0]["variants"].values():
            scoped = variant["policies"]["scoped"]
            self.assertEqual(scoped["decision"], "clarify")
            self.assertIsNone(scoped["evidence_id"])
            self.assertEqual(scoped["missing_fields"], [])
            self.assertEqual(variant["policies"]["unscoped"]["evidence_id"], "available")

    def test_scope_filter_still_leaves_payment_method_to_the_ranker(self):
        report = run_cases(
            cards=[
                card("debit-policy", "deny"),
                card("credit-policy", "accept", QUERY, payment_method="credit"),
            ],
            situations=[situation("debit", "debit-policy", "deny")],
        )

        for variant in report["cases"][0]["variants"].values():
            self.assertEqual(variant["policies"]["scoped"]["evidence_id"], "credit-policy")
        self.assertEqual(report["summary"]["scoped"]["wrong_scope"], 0)
        self.assertEqual(report["summary"]["scoped"]["wrong_payment_method"], 2)
        self.assertEqual(report["summary"]["scoped"]["pairs_both_correct"], 0)


if __name__ == "__main__":
    unittest.main()
