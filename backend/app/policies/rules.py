from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol


@dataclass(frozen=True)
class RuleResult:
    outcome: str
    passed: bool
    message: str
    details: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def pass_(cls, message: str, **details: Any) -> "RuleResult":
        return cls("pass", True, message, details)

    @classmethod
    def fail(cls, message: str, **details: Any) -> "RuleResult":
        return cls("fail", False, message, details)

    @classmethod
    def warn(cls, message: str, **details: Any) -> "RuleResult":
        return cls("warn", True, message, details)

    @classmethod
    def not_applicable(cls, message: str, **details: Any) -> "RuleResult":
        return cls("not_applicable", True, message, details)


class RuleCheck(Protocol):
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        ...


def normalize(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip().lower()
    return value


def normalize_set(values: list[Any]) -> set[Any]:
    return {normalize(value) for value in values}


def get_field(data: dict[str, Any], path: str) -> Any:
    current: Any = data
    for part in path.split("."):
        if isinstance(current, dict):
            current = current.get(part)
        elif isinstance(current, list):
            try:
                current = current[int(part)]
            except (ValueError, IndexError):
                return None
        else:
            return None
    return current


class MinValueCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        value = get_field(data, rule["field"])
        minimum = rule["min"]
        if value is None:
            return RuleResult.fail(f"{rule['field']} is missing", actual=value, expected=f">= {minimum}")
        passed = float(value) >= float(minimum)
        message = f"{rule['field']} {value} {'meets' if passed else 'is below'} minimum {minimum}"
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            message, actual=value, expected=f">= {minimum}"
        )


class MaxValueCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        value = get_field(data, rule["field"])
        maximum = rule["max"]
        if value is None:
            return RuleResult.fail(f"{rule['field']} is missing", actual=value, expected=f"<= {maximum}")
        passed = float(value) <= float(maximum)
        message = f"{rule['field']} {value} {'meets' if passed else 'exceeds'} maximum {maximum}"
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            message, actual=value, expected=f"<= {maximum}"
        )


class BetweenValueCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        value = get_field(data, rule["field"])
        minimum = rule.get("min")
        maximum = rule.get("max")
        if value is None:
            return RuleResult.fail(f"{rule['field']} is missing", actual=value)
        passed = (minimum is None or float(value) >= float(minimum)) and (
            maximum is None or float(value) <= float(maximum)
        )
        expected = f"{minimum if minimum is not None else '-inf'} to {maximum if maximum is not None else 'inf'}"
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"{rule['field']} {value} {'falls within' if passed else 'falls outside'} {expected}",
            actual=value,
            expected=expected,
        )


class BooleanEqualsCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        value = bool(get_field(data, rule["field"]))
        expected = bool(rule["expected"])
        passed = value is expected
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"{rule['field']} is {value}; expected {expected}", actual=value, expected=expected
        )


class InSetCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        value = get_field(data, rule["field"])
        values = normalize_set(rule["values"])
        passed = normalize(value) in values
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"{rule['field']} {value!r} {'is' if passed else 'is not'} in allowed set",
            actual=value,
            expected=rule["values"],
        )


class NotInSetCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        value = get_field(data, rule["field"])
        values = normalize_set(rule["values"])
        passed = normalize(value) not in values
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"{rule['field']} {value!r} {'is not' if passed else 'is'} excluded",
            actual=value,
            excluded=rule["values"],
        )


class TextNotContainsAnyCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        value = str(get_field(data, rule["field"]) or "").lower()
        blocked = [item.lower() for item in rule["values"]]
        matched = [item for item in blocked if item in value]
        passed = not matched
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"{rule['field']} {'does not contain' if passed else 'contains'} excluded terms",
            actual=value,
            matched=matched,
        )


class TextContainsAnyCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        value = str(get_field(data, rule["field"]) or "").lower()
        required = [item.lower() for item in rule["values"]]
        matched = [item for item in required if item in value]
        passed = bool(matched)
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"{rule['field']} {'contains' if passed else 'does not contain'} required terms",
            actual=value,
            matched=matched,
        )


class AnyTextNotContainsAnyCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        fields = rule["fields"]
        values = [str(get_field(data, field_path) or "") for field_path in fields]
        combined = " ".join(values).lower()
        blocked = [item.lower() for item in rule["values"]]
        matched = [item for item in blocked if item in combined]
        passed = not matched
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"{', '.join(fields)} {'avoid' if passed else 'include'} excluded terms",
            actual=combined,
            matched=matched,
        )


class AnyTextContainsAnyCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        fields = rule["fields"]
        values = [str(get_field(data, field_path) or "") for field_path in fields]
        combined = " ".join(values).lower()
        required = [item.lower() for item in rule["values"]]
        matched = [item for item in required if item in combined]
        passed = bool(matched)
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"{', '.join(fields)} {'include' if passed else 'do not include'} required terms",
            actual=combined,
            matched=matched,
        )


class AllCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        results = [factory.evaluate(data, child) for child in rule["rules"]]
        failed = [result for result in results if not result.passed]
        if failed:
            return RuleResult.fail(
                "; ".join(result.message for result in failed),
                child_results=[result.__dict__ for result in results],
            )
        return RuleResult.pass_(
            "All nested criteria passed",
            child_results=[result.__dict__ for result in results],
        )


class AnyCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        results = [factory.evaluate(data, child) for child in rule["rules"]]
        passed = [result for result in results if result.passed and result.outcome != "not_applicable"]
        if passed:
            return RuleResult.pass_(
                "At least one nested criterion passed",
                child_results=[result.__dict__ for result in results],
            )
        return RuleResult.fail(
            "No nested criteria passed",
            child_results=[result.__dict__ for result in results],
        )


class ConditionalCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        condition = factory.evaluate(data, rule["when"])
        if not condition.passed or condition.outcome == "not_applicable":
            return RuleResult.not_applicable("Condition did not apply", condition=condition.__dict__)
        result = factory.evaluate(data, rule["then"])
        return RuleResult(
            result.outcome,
            result.passed,
            f"Condition applied: {result.message}",
            {"condition": condition.__dict__, "then": result.__dict__},
        )


class MinGuarantorValueCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        guarantors = data.get("guarantors", [])
        threshold = float(rule.get("ownership_threshold", 0))
        applicable = [
            guarantor
            for guarantor in guarantors
            if float(guarantor.get("ownership_percent") or 0) >= threshold
        ]
        if not applicable:
            return RuleResult.fail("No applicable guarantors found", threshold=threshold)
        minimum = float(rule["min"])
        values = [guarantor.get(rule["field"]) for guarantor in applicable]
        missing = [value for value in values if value is None]
        passed = not missing and all(float(value) >= minimum for value in values)
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"Guarantor {rule['field']} values {values} {'meet' if passed else 'do not meet'} minimum {minimum}",
            actual=values,
            expected=f">= {minimum}",
        )


class GuarantorBooleanCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        guarantors = data.get("guarantors", [])
        threshold = float(rule.get("ownership_threshold", 0))
        applicable = [
            guarantor
            for guarantor in guarantors
            if float(guarantor.get("ownership_percent") or 0) >= threshold
        ]
        if not applicable:
            return RuleResult.fail("No applicable guarantors found", threshold=threshold)
        expected = bool(rule["expected"])
        mode = rule.get("mode", "all")
        values = [bool(guarantor.get(rule["field"])) for guarantor in applicable]
        passed = all(value is expected for value in values) if mode == "all" else any(
            value is expected for value in values
        )
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"Guarantor {rule['field']} values {values}; expected {expected} ({mode})",
            actual=values,
            expected=expected,
        )


class GuarantorCitizenshipCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        expected = normalize(rule.get("expected", "US"))
        guarantors = data.get("guarantors", [])
        values = [normalize(guarantor.get("citizenship")) for guarantor in guarantors]
        passed = bool(values) and all(value == expected for value in values)
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"Guarantor citizenship values {values}; expected {expected}",
            actual=values,
            expected=expected,
        )


class GuarantorEventAgeMinCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        field_name = rule["field"]
        minimum = float(rule["min_years"])
        no_event_passes = bool(rule.get("no_event_passes", True))
        values = [guarantor.get(field_name) for guarantor in data.get("guarantors", [])]
        if not values:
            return RuleResult.fail("No guarantors found", field=field_name)
        failed_values = []
        for value in values:
            if value is None and no_event_passes:
                continue
            if value is None or float(value) < minimum:
                failed_values.append(value)
        passed = not failed_values
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"Guarantor {field_name} seasoning values {values} {'meet' if passed else 'do not meet'} {minimum} years",
            actual=values,
            expected=f">= {minimum} years or no event",
        )


class GuarantorNoNegativeFlagCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        fields = rule["fields"]
        negatives: dict[str, list[str]] = {}
        for guarantor in data.get("guarantors", []):
            flagged = [field_name for field_name in fields if bool(guarantor.get(field_name))]
            if flagged:
                negatives[guarantor.get("name", "guarantor")] = flagged
        passed = not negatives
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            "No guarantor negative-credit flags found" if passed else "Guarantor negative-credit flags found",
            negatives=negatives,
        )


class ComparableCreditPercentCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        requested = float(get_field(data, "loan_request.amount") or 0)
        comparable = float(get_field(data, "business_credit.comparable_credit_amount") or 0)
        percent = float(rule["percent"])
        required = requested * percent / 100
        passed = comparable >= required
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"Comparable credit {comparable:,.0f} {'meets' if passed else 'is below'} {percent:.0f}% of request ({required:,.0f})",
            actual=comparable,
            expected=required,
        )


class EquipmentAgeMaxCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        model_year = get_field(data, rule.get("field", "equipment.model_year"))
        if model_year is None:
            return RuleResult.fail("Equipment model year is missing")
        age = int(rule.get("as_of_year") or date.today().year) - int(model_year)
        maximum = int(rule["max_years"])
        passed = age <= maximum
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"Equipment age {age} years {'meets' if passed else 'exceeds'} maximum {maximum}",
            actual=age,
            expected=f"<= {maximum}",
        )


class AmountLimitByTextCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        amount = float(get_field(data, "loan_request.amount") or 0)
        combined = " ".join(
            str(get_field(data, field_path) or "") for field_path in rule["fields"]
        ).lower()
        default_limit = rule.get("default_max")
        selected_limit = default_limit
        matched_group = "default"
        for group in rule["groups"]:
            terms = [term.lower() for term in group["terms"]]
            if any(term in combined for term in terms):
                selected_limit = group["max"]
                matched_group = group["name"]
                break
        if selected_limit is None:
            return RuleResult.not_applicable("No amount limit matched", text=combined)
        passed = amount <= float(selected_limit)
        return (RuleResult.pass_ if passed else RuleResult.fail)(
            f"Requested amount {amount:,.0f} {'is within' if passed else 'exceeds'} {matched_group} limit {float(selected_limit):,.0f}",
            actual=amount,
            expected=selected_limit,
            group=matched_group,
        )


class DocumentationRequiredCheck:
    def evaluate(self, data: dict[str, Any], rule: dict[str, Any], factory: "RuleFactory") -> RuleResult:
        return RuleResult.warn(
            rule.get("message", "Additional documentation required"),
            documents=rule.get("documents", []),
        )


class RuleFactory:
    def __init__(self) -> None:
        self._checks: dict[str, RuleCheck] = {
            "min_value": MinValueCheck(),
            "max_value": MaxValueCheck(),
            "between_value": BetweenValueCheck(),
            "boolean_equals": BooleanEqualsCheck(),
            "in_set": InSetCheck(),
            "not_in_set": NotInSetCheck(),
            "text_not_contains_any": TextNotContainsAnyCheck(),
            "text_contains_any": TextContainsAnyCheck(),
            "any_text_not_contains_any": AnyTextNotContainsAnyCheck(),
            "any_text_contains_any": AnyTextContainsAnyCheck(),
            "all": AllCheck(),
            "any": AnyCheck(),
            "conditional": ConditionalCheck(),
            "min_guarantor_value": MinGuarantorValueCheck(),
            "guarantor_boolean": GuarantorBooleanCheck(),
            "guarantor_citizenship": GuarantorCitizenshipCheck(),
            "guarantor_event_age_min": GuarantorEventAgeMinCheck(),
            "guarantor_no_negative_flags": GuarantorNoNegativeFlagCheck(),
            "comparable_credit_percent": ComparableCreditPercentCheck(),
            "equipment_age_max": EquipmentAgeMaxCheck(),
            "amount_limit_by_text": AmountLimitByTextCheck(),
            "documentation_required": DocumentationRequiredCheck(),
        }

    def register(self, rule_type: str, check: RuleCheck) -> None:
        self._checks[rule_type] = check

    def evaluate(self, data: dict[str, Any], rule: dict[str, Any]) -> RuleResult:
        rule_type = rule.get("type")
        if rule_type not in self._checks:
            return RuleResult.fail(f"Unknown rule type: {rule_type}", rule=rule)
        return self._checks[rule_type].evaluate(data, rule, self)
