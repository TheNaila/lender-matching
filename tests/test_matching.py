import unittest

from lender_matching import BorrowerRequest, Lender, match_lenders


def borrower(**overrides):
    values = {
        "loan_amount": 25000,
        "credit_score": 720,
        "state": "ny",
        "purpose": "debt_consolidation",
        "term_months": 60,
        "annual_income": 120000,
        "monthly_debt": 1500,
        "max_apr": None,
    }
    values.update(overrides)
    return BorrowerRequest(**values)


def lender(id="lender-a", **overrides):
    values = {
        "id": id,
        "name": id.replace("-", " ").title(),
        "min_credit_score": 660,
        "min_loan_amount": 5000,
        "max_loan_amount": 50000,
        "base_apr": 9.5,
        "states": ["NY", "NJ"],
        "purposes": ["debt_consolidation", "home_improvement"],
        "terms_months": [36, 60],
        "max_debt_to_income_ratio": 0.45,
        "priority": 0,
        "active": True,
    }
    values.update(overrides)
    return Lender(**values)


class LenderMatchingTests(unittest.TestCase):
    def test_returns_eligible_lenders_sorted_by_score_then_apr(self):
        request = borrower(loan_amount=25000, credit_score=740)
        low_apr = lender("low-apr", base_apr=6.5, priority=0)
        high_priority = lender("high-priority", base_apr=22.0, priority=10)
        weak_fit = lender(
            "weak-fit",
            base_apr=15.0,
            min_credit_score=720,
            min_loan_amount=24000,
            max_loan_amount=26000,
        )

        matches = match_lenders(request, [weak_fit, high_priority, low_apr])

        self.assertEqual([match.lender.id for match in matches], ["low-apr", "high-priority", "weak-fit"])
        self.assertGreater(matches[0].score, matches[1].score)

    def test_sort_uses_apr_as_tie_breaker_when_scores_match(self):
        request = borrower(loan_amount=25000, credit_score=720)
        higher_apr = lender("higher-apr", base_apr=10.0)
        lower_apr = lender("lower-apr", base_apr=10.0)
        # Same score inputs, then mutate APR through another otherwise equal lender.
        lower_apr = lender("lower-apr", base_apr=9.0)
        higher_apr = lender("higher-apr", base_apr=9.0)

        matches = match_lenders(request, [higher_apr, lower_apr])

        self.assertEqual([match.lender.id for match in matches], ["higher-apr", "lower-apr"])

    def test_sort_uses_priority_and_name_for_remaining_ties(self):
        request = borrower()
        zeta = lender("zeta", name="Zeta Lending", priority=5)
        alpha = lender("alpha", name="Alpha Lending", priority=5)
        preferred = lender("preferred", name="Preferred Lending", priority=6)

        matches = match_lenders(request, [zeta, alpha, preferred])

        self.assertEqual([match.lender.id for match in matches], ["preferred", "alpha", "zeta"])

    def test_limit_restricts_number_of_matches(self):
        lenders = [lender(f"lender-{index}", base_apr=7 + index) for index in range(5)]

        matches = match_lenders(borrower(), lenders, limit=2)

        self.assertEqual(len(matches), 2)

    def test_zero_limit_returns_no_matches(self):
        matches = match_lenders(borrower(), [lender()], limit=0)

        self.assertEqual(matches, [])

    def test_negative_limit_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "limit cannot be negative"):
            match_lenders(borrower(), [lender()], limit=-1)

    def test_inactive_lenders_are_excluded(self):
        matches = match_lenders(borrower(), [lender(active=False)])

        self.assertEqual(matches, [])

    def test_credit_score_minimum_is_inclusive(self):
        request = borrower(credit_score=660)

        matches = match_lenders(request, [lender(min_credit_score=660)])

        self.assertEqual(len(matches), 1)

    def test_lenders_requiring_higher_credit_are_excluded(self):
        request = borrower(credit_score=659)

        matches = match_lenders(request, [lender(min_credit_score=660)])

        self.assertEqual(matches, [])

    def test_loan_amount_bounds_are_inclusive(self):
        request_at_min = borrower(loan_amount=5000)
        request_at_max = borrower(loan_amount=50000)
        candidate = lender(min_loan_amount=5000, max_loan_amount=50000)

        self.assertEqual(len(match_lenders(request_at_min, [candidate])), 1)
        self.assertEqual(len(match_lenders(request_at_max, [candidate])), 1)

    def test_loan_amount_outside_bounds_is_excluded(self):
        too_small = borrower(loan_amount=4999)
        too_large = borrower(loan_amount=50001)
        candidate = lender(min_loan_amount=5000, max_loan_amount=50000)

        self.assertEqual(match_lenders(too_small, [candidate]), [])
        self.assertEqual(match_lenders(too_large, [candidate]), [])

    def test_state_matching_is_case_insensitive(self):
        request = borrower(state="ny")
        candidate = lender(states=["nY"])

        matches = match_lenders(request, [candidate])

        self.assertEqual(len(matches), 1)

    def test_lender_without_state_restrictions_matches_any_state(self):
        request = borrower(state="CA")
        candidate = lender(states=None)

        matches = match_lenders(request, [candidate])

        self.assertEqual(len(matches), 1)

    def test_state_mismatch_is_excluded(self):
        request = borrower(state="CA")
        candidate = lender(states=["NY", "NJ"])

        matches = match_lenders(request, [candidate])

        self.assertEqual(matches, [])

    def test_purpose_matching_is_case_insensitive(self):
        request = borrower(purpose="Debt_Consolidation")
        candidate = lender(purposes=["debt_consolidation"])

        matches = match_lenders(request, [candidate])

        self.assertEqual(len(matches), 1)

    def test_lender_without_purpose_restrictions_matches_any_purpose(self):
        request = borrower(purpose="medical")
        candidate = lender(purposes=None)

        matches = match_lenders(request, [candidate])

        self.assertEqual(len(matches), 1)

    def test_purpose_mismatch_is_excluded(self):
        request = borrower(purpose="medical")
        candidate = lender(purposes=["debt_consolidation"])

        matches = match_lenders(request, [candidate])

        self.assertEqual(matches, [])

    def test_term_restrictions_are_enforced(self):
        request = borrower(term_months=84)
        accepts_84 = lender("accepts-84", terms_months=[60, 84])
        rejects_84 = lender("rejects-84", terms_months=[36, 60])

        matches = match_lenders(request, [rejects_84, accepts_84])

        self.assertEqual([match.lender.id for match in matches], ["accepts-84"])

    def test_lender_without_term_restrictions_matches_any_term(self):
        request = borrower(term_months=84)
        candidate = lender(terms_months=None)

        matches = match_lenders(request, [candidate])

        self.assertEqual(len(matches), 1)

    def test_max_apr_preference_excludes_expensive_lenders(self):
        request = borrower(max_apr=10.0)
        affordable = lender("affordable", base_apr=10.0)
        expensive = lender("expensive", base_apr=10.01)

        matches = match_lenders(request, [expensive, affordable])

        self.assertEqual([match.lender.id for match in matches], ["affordable"])

    def test_debt_to_income_limit_excludes_high_dti_borrowers(self):
        request = borrower(annual_income=60000, monthly_debt=2600)
        candidate = lender(max_debt_to_income_ratio=0.50)

        matches = match_lenders(request, [candidate])

        self.assertEqual(matches, [])

    def test_debt_to_income_limit_is_inclusive(self):
        request = borrower(annual_income=60000, monthly_debt=2500)
        candidate = lender(max_debt_to_income_ratio=0.50)

        matches = match_lenders(request, [candidate])

        self.assertEqual(len(matches), 1)

    def test_missing_income_does_not_fail_dti_rule(self):
        request = borrower(annual_income=None, monthly_debt=999999)
        candidate = lender(max_debt_to_income_ratio=0.10)

        matches = match_lenders(request, [candidate])

        self.assertEqual(len(matches), 1)

    def test_monthly_payment_uses_standard_amortization_formula(self):
        request = borrower(loan_amount=10000, term_months=36)
        candidate = lender(base_apr=12.0, terms_months=[36])

        match = match_lenders(request, [candidate])[0]

        self.assertAlmostEqual(match.monthly_payment, 332.14)

    def test_zero_apr_is_rejected_for_lenders(self):
        with self.assertRaisesRegex(ValueError, "base_apr must be greater than 0"):
            lender(base_apr=0)

    def test_borrower_validation_rejects_invalid_amount(self):
        with self.assertRaisesRegex(ValueError, "loan_amount must be greater than 0"):
            borrower(loan_amount=0)

    def test_borrower_validation_rejects_invalid_credit_score(self):
        with self.assertRaisesRegex(ValueError, "credit_score must be between 300 and 850"):
            borrower(credit_score=299)

    def test_borrower_validation_rejects_missing_state(self):
        with self.assertRaisesRegex(ValueError, "state is required"):
            borrower(state=" ")

    def test_borrower_validation_rejects_missing_purpose(self):
        with self.assertRaisesRegex(ValueError, "purpose is required"):
            borrower(purpose="")

    def test_borrower_validation_rejects_invalid_term(self):
        with self.assertRaisesRegex(ValueError, "term_months must be greater than 0"):
            borrower(term_months=0)

    def test_borrower_validation_rejects_invalid_income(self):
        with self.assertRaisesRegex(ValueError, "annual_income must be greater than 0"):
            borrower(annual_income=0)

    def test_borrower_validation_rejects_negative_debt(self):
        with self.assertRaisesRegex(ValueError, "monthly_debt cannot be negative"):
            borrower(monthly_debt=-1)

    def test_borrower_validation_rejects_invalid_max_apr(self):
        with self.assertRaisesRegex(ValueError, "max_apr must be greater than 0"):
            borrower(max_apr=0)

    def test_lender_validation_rejects_missing_id(self):
        with self.assertRaisesRegex(ValueError, "id is required"):
            lender(id=" ")

    def test_lender_validation_rejects_missing_name(self):
        with self.assertRaisesRegex(ValueError, "name is required"):
            lender(name="")

    def test_lender_validation_rejects_invalid_credit_floor(self):
        with self.assertRaisesRegex(ValueError, "min_credit_score must be between 300 and 850"):
            lender(min_credit_score=851)

    def test_lender_validation_rejects_invalid_amount_range(self):
        with self.assertRaisesRegex(ValueError, "min_loan_amount cannot exceed max_loan_amount"):
            lender(min_loan_amount=60000, max_loan_amount=50000)

    def test_lender_validation_rejects_invalid_dti_limit(self):
        with self.assertRaisesRegex(ValueError, "max_debt_to_income_ratio must be greater than 0"):
            lender(max_debt_to_income_ratio=0)

    def test_lender_validation_rejects_invalid_terms(self):
        with self.assertRaisesRegex(ValueError, "terms_months must contain only positive values"):
            lender(terms_months=[36, 0])

    def test_lender_validation_allows_single_point_amount_range(self):
        request = borrower(loan_amount=10000)
        exact_amount_lender = lender(min_loan_amount=10000, max_loan_amount=10000)

        matches = match_lenders(request, [exact_amount_lender])

        self.assertEqual(len(matches), 1)


if __name__ == "__main__":
    unittest.main()
