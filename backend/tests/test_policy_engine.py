from app.domain.application import (
    ApplicationSnapshot,
    BusinessCreditSnapshot,
    BusinessSnapshot,
    EquipmentSnapshot,
    LoanRequestSnapshot,
    PersonalGuarantorSnapshot,
)
from app.policies.engine import CriterionDefinition, LenderPolicyDefinition, PolicyEngine, ProgramDefinition


def make_application(**overrides):
    values = {
        "business": BusinessSnapshot(
            legal_name="Test Co",
            industry="Construction",
            state="TX",
            years_in_business=5,
            fleet_size=6,
        ),
        "guarantors": [
            PersonalGuarantorSnapshot(
                name="Owner",
                ownership_percent=100,
                fico_score=720,
                is_homeowner=True,
                citizenship="US",
                bankruptcies_discharged_years_ago=None,
            )
        ],
        "business_credit": BusinessCreditSnapshot(
            paynet_score=680,
            comparable_credit_amount=100000,
            revolving_available_percent=55,
        ),
        "loan_request": LoanRequestSnapshot(amount=100000, term_months=60),
        "equipment": EquipmentSnapshot(
            equipment_type="Excavator",
            category="Construction Equipment",
            model_year=2022,
            essential_use=True,
        ),
    }
    values.update(overrides)
    return ApplicationSnapshot(**values)


def test_policy_engine_selects_eligible_program_with_explanations():
    lender = LenderPolicyDefinition(
        id="lender-1",
        name="Test Lender",
        criteria=[
            CriterionDefinition(
                key="state_allowed",
                description="State must be allowed",
                rule_json={"type": "not_in_set", "field": "business.state", "values": ["CA"]},
            )
        ],
        programs=[
            ProgramDefinition(
                id="program-a",
                name="A Tier",
                max_amount=150000,
                criteria=[
                    CriterionDefinition(
                        key="fico_700",
                        description="FICO must be at least 700",
                        rule_json={"type": "min_guarantor_value", "field": "fico_score", "min": 700},
                        weight=2,
                    ),
                    CriterionDefinition(
                        key="comparable_70",
                        description="Comparable credit at 70%",
                        rule_json={"type": "comparable_credit_percent", "percent": 70},
                    ),
                ],
            )
        ],
    )

    result = PolicyEngine().evaluate_lender(make_application(), lender)

    assert result.eligible is True
    assert result.selected_program and result.selected_program.name == "A Tier"
    assert result.fit_score == 100
    assert {criterion.key for criterion in result.criteria} >= {"state_allowed", "fico_700"}


def test_required_failure_blocks_match_but_preserves_reasoning():
    lender = LenderPolicyDefinition(
        id="lender-1",
        name="Test Lender",
        programs=[
            ProgramDefinition(
                id="program-a",
                name="A Tier",
                criteria=[
                    CriterionDefinition(
                        key="paynet_700",
                        description="PayNet must be at least 700",
                        rule_json={"type": "min_value", "field": "business_credit.paynet_score", "min": 700},
                    )
                ],
            )
        ],
    )

    result = PolicyEngine().evaluate_lender(make_application(), lender)

    assert result.eligible is False
    assert result.fit_score == 0
    assert result.criteria[0].outcome == "fail"
    assert "paynet_700" in result.summary


def test_conditional_rule_is_not_applicable_when_condition_does_not_match():
    lender = LenderPolicyDefinition(
        id="lender-1",
        name="Conditional Lender",
        programs=[
            ProgramDefinition(
                id="program-a",
                name="General",
                criteria=[
                    CriterionDefinition(
                        key="trucking_fleet_size",
                        description="Trucking applicants need fleet size",
                        rule_json={
                            "type": "conditional",
                            "when": {
                                "type": "any_text_contains_any",
                                "fields": ["business.industry", "equipment.category"],
                                "values": ["trucking"],
                            },
                            "then": {"type": "min_value", "field": "business.fleet_size", "min": 5},
                        },
                    )
                ],
            )
        ],
    )

    result = PolicyEngine().evaluate_lender(make_application(), lender)

    assert result.eligible is True
    assert result.criteria[0].outcome == "not_applicable"
    assert result.fit_score == 100


def test_lender_level_required_failure_blocks_even_when_program_passes():
    lender = LenderPolicyDefinition(
        id="lender-1",
        name="Test Lender",
        criteria=[
            CriterionDefinition(
                key="blocked_state",
                description="State is blocked",
                rule_json={"type": "not_in_set", "field": "business.state", "values": ["TX"]},
            )
        ],
        programs=[
            ProgramDefinition(
                id="program-a",
                name="A Tier",
                criteria=[
                    CriterionDefinition(
                        key="always_passes",
                        description="Always passes",
                        rule_json={"type": "min_value", "field": "loan_request.amount", "min": 1},
                    )
                ],
            )
        ],
    )

    result = PolicyEngine().evaluate_lender(make_application(), lender)

    assert result.eligible is False
    assert "blocked_state" in result.summary


def test_program_amount_and_term_limits_are_enforced():
    lender = LenderPolicyDefinition(
        id="lender-1",
        name="Amount Lender",
        programs=[
            ProgramDefinition(
                id="program-a",
                name="Small Ticket",
                min_amount=25000,
                max_amount=75000,
                max_term_months=48,
                criteria=[],
            )
        ],
    )

    result = PolicyEngine().evaluate_lender(make_application(), lender)

    assert result.eligible is False
    keys = {criterion.key for criterion in result.criteria}
    assert "small_ticket_amount_range" in keys
    assert "small_ticket_max_term" in keys
