import pytest

from app.policies.rules import RuleFactory, get_field


@pytest.fixture
def factory() -> RuleFactory:
    return RuleFactory()


@pytest.fixture
def sample_data() -> dict:
    return {
        "business": {
            "legal_name": "Test Co",
            "industry": "Construction",
            "state": "TX",
            "years_in_business": 5,
            "fleet_size": 6,
        },
        "guarantors": [
            {
                "name": "Owner",
                "ownership_percent": 100,
                "fico_score": 720,
                "is_homeowner": True,
                "citizenship": "US",
                "bankruptcies_discharged_years_ago": 6,
                "has_judgments": False,
                "has_foreclosures": False,
                "has_repossessions": False,
                "has_tax_liens": False,
                "collections_or_chargeoffs_last_3_years": False,
            }
        ],
        "business_credit": {
            "paynet_score": 680,
            "comparable_credit_amount": 100000,
            "revolving_available_percent": 55,
        },
        "loan_request": {"amount": 100000, "term_months": 60, "sale_leaseback": False},
        "equipment": {
            "equipment_type": "Excavator",
            "category": "Construction Equipment",
            "model_year": 2022,
        },
    }


def test_get_field_supports_nested_and_list_paths(sample_data):
    assert get_field(sample_data, "business.state") == "TX"
    assert get_field(sample_data, "guarantors.0.fico_score") == 720
    assert get_field(sample_data, "missing.path") is None


@pytest.mark.parametrize(
    ("rule", "expected_passed", "expected_outcome"),
    [
        ({"type": "min_value", "field": "business_credit.paynet_score", "min": 650}, True, "pass"),
        ({"type": "min_value", "field": "business_credit.paynet_score", "min": 700}, False, "fail"),
        ({"type": "max_value", "field": "loan_request.amount", "max": 150000}, True, "pass"),
        ({"type": "max_value", "field": "loan_request.amount", "max": 50000}, False, "fail"),
        (
            {"type": "between_value", "field": "loan_request.amount", "min": 50000, "max": 150000},
            True,
            "pass",
        ),
        ({"type": "boolean_equals", "field": "loan_request.sale_leaseback", "expected": False}, True, "pass"),
        ({"type": "in_set", "field": "business.state", "values": ["TX", "AR"]}, True, "pass"),
        ({"type": "not_in_set", "field": "business.state", "values": ["CA"]}, True, "pass"),
        (
            {"type": "text_not_contains_any", "field": "business.industry", "values": ["cannabis"]},
            True,
            "pass",
        ),
        (
            {"type": "text_contains_any", "field": "business.industry", "values": ["construction"]},
            True,
            "pass",
        ),
        (
            {
                "type": "any_text_not_contains_any",
                "fields": ["business.industry", "equipment.category"],
                "values": ["cannabis"],
            },
            True,
            "pass",
        ),
        (
            {
                "type": "any_text_contains_any",
                "fields": ["business.industry", "equipment.category"],
                "values": ["construction"],
            },
            True,
            "pass",
        ),
        (
            {
                "type": "min_guarantor_value",
                "field": "fico_score",
                "min": 700,
                "ownership_threshold": 20,
            },
            True,
            "pass",
        ),
        (
            {"type": "guarantor_boolean", "field": "is_homeowner", "expected": True, "mode": "all"},
            True,
            "pass",
        ),
        ({"type": "guarantor_citizenship", "expected": "US"}, True, "pass"),
        (
            {
                "type": "guarantor_event_age_min",
                "field": "bankruptcies_discharged_years_ago",
                "min_years": 5,
                "no_event_passes": True,
            },
            True,
            "pass",
        ),
        (
            {
                "type": "guarantor_no_negative_flags",
                "fields": [
                    "has_judgments",
                    "has_foreclosures",
                    "has_repossessions",
                    "has_tax_liens",
                    "collections_or_chargeoffs_last_3_years",
                ],
            },
            True,
            "pass",
        ),
        ({"type": "comparable_credit_percent", "percent": 70}, True, "pass"),
        ({"type": "equipment_age_max", "max_years": 10, "as_of_year": 2026}, True, "pass"),
        (
            {
                "type": "amount_limit_by_text",
                "fields": ["business.industry", "equipment.category"],
                "default_max": 250000,
                "groups": [{"name": "construction", "terms": ["construction"], "max": 200000}],
            },
            True,
            "pass",
        ),
        ({"type": "documentation_required", "message": "Provide bank statements"}, True, "warn"),
    ],
)
def test_rule_factory_pass_and_fail_cases(factory, sample_data, rule, expected_passed, expected_outcome):
    result = factory.evaluate(sample_data, rule)
    assert result.passed is expected_passed
    assert result.outcome == expected_outcome


def test_all_rule_requires_every_child_to_pass(factory, sample_data):
    rule = {
        "type": "all",
        "rules": [
            {"type": "min_value", "field": "business_credit.paynet_score", "min": 650},
            {"type": "max_value", "field": "loan_request.amount", "max": 150000},
        ],
    }
    assert factory.evaluate(sample_data, rule).passed is True


def test_any_rule_passes_when_one_child_passes(factory, sample_data):
    rule = {
        "type": "any",
        "rules": [
            {"type": "min_value", "field": "business_credit.paynet_score", "min": 900},
            {"type": "min_value", "field": "business_credit.paynet_score", "min": 650},
        ],
    }
    assert factory.evaluate(sample_data, rule).passed is True


def test_conditional_rule_applies_then_branch(factory, sample_data):
    rule = {
        "type": "conditional",
        "when": {"type": "in_set", "field": "business.state", "values": ["TX"]},
        "then": {"type": "min_value", "field": "business.fleet_size", "min": 5},
    }
    result = factory.evaluate(sample_data, rule)
    assert result.passed is True
    assert result.outcome == "pass"


def test_conditional_rule_is_not_applicable_when_condition_fails(factory, sample_data):
    rule = {
        "type": "conditional",
        "when": {"type": "in_set", "field": "business.state", "values": ["CA"]},
        "then": {"type": "min_value", "field": "business.fleet_size", "min": 5},
    }
    result = factory.evaluate(sample_data, rule)
    assert result.outcome == "not_applicable"


def test_unknown_rule_type_fails(factory, sample_data):
    result = factory.evaluate(sample_data, {"type": "does_not_exist"})
    assert result.passed is False
    assert result.outcome == "fail"
    assert "Unknown rule type" in result.message
