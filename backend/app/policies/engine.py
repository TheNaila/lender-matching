from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field

from app.domain.application import ApplicationSnapshot
from app.policies.rules import RuleFactory


class CriterionDefinition(BaseModel):
    id: str | None = None
    key: str
    description: str
    severity: str = "required"
    weight: float = 1
    rule_json: dict[str, Any]
    source_reference: str | None = None
    enabled: bool = True


class ProgramDefinition(BaseModel):
    id: str | None = None
    name: str
    tier: str | None = None
    min_amount: float | None = None
    max_amount: float | None = None
    max_term_months: int | None = None
    rate_text: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    criteria: list[CriterionDefinition] = Field(default_factory=list)


class LenderPolicyDefinition(BaseModel):
    id: str | None = None
    name: str
    active: bool = True
    version: str = "2025"
    contact: dict[str, Any] = Field(default_factory=dict)
    criteria: list[CriterionDefinition] = Field(default_factory=list)
    programs: list[ProgramDefinition] = Field(default_factory=list)


@dataclass(frozen=True)
class CriterionEvaluation:
    criterion_id: str | None
    key: str
    outcome: str
    passed: bool
    severity: str
    weight: float
    message: str
    details: dict[str, Any] = field(default_factory=dict)

    @property
    def required_failure(self) -> bool:
        return self.severity == "required" and not self.passed

    @property
    def score_applicable(self) -> bool:
        return self.severity != "documentation" and self.outcome != "not_applicable"


@dataclass(frozen=True)
class ProgramEvaluation:
    program: ProgramDefinition | None
    eligible: bool
    fit_score: float
    summary: str
    criteria: list[CriterionEvaluation]


@dataclass(frozen=True)
class LenderEvaluation:
    lender: LenderPolicyDefinition
    selected_program: ProgramDefinition | None
    eligible: bool
    fit_score: float
    summary: str
    criteria: list[CriterionEvaluation]


class PolicyEngine:
    def __init__(self, rule_factory: RuleFactory | None = None):
        self.rule_factory = rule_factory or RuleFactory()

    def evaluate_lender(
        self, application: ApplicationSnapshot, lender: LenderPolicyDefinition
    ) -> LenderEvaluation:
        data = application.model_dump()
        lender_results = self._evaluate_criteria(data, lender.criteria)
        programs = lender.programs or [ProgramDefinition(name="Default")]
        program_evaluations = [
            self._evaluate_program(data, lender_results, program) for program in programs
        ]
        best = max(program_evaluations, key=lambda item: (item.eligible, item.fit_score))
        eligible = best.eligible and not any(result.required_failure for result in lender_results)
        summary = self._summary(lender.name, best.program, eligible, best.criteria)
        return LenderEvaluation(
            lender=lender,
            selected_program=best.program,
            eligible=eligible,
            fit_score=best.fit_score if eligible else best.fit_score,
            summary=summary,
            criteria=best.criteria,
        )

    def _evaluate_program(
        self,
        data: dict[str, Any],
        lender_results: list[CriterionEvaluation],
        program: ProgramDefinition,
    ) -> ProgramEvaluation:
        implicit_program_criteria = self._program_amount_and_term_criteria(program)
        program_results = self._evaluate_criteria(
            data, implicit_program_criteria + [item for item in program.criteria if item.enabled]
        )
        criteria = lender_results + program_results
        eligible = not any(result.required_failure for result in criteria)
        score = self._score(criteria)
        return ProgramEvaluation(
            program=program,
            eligible=eligible,
            fit_score=score,
            summary="Eligible" if eligible else "Not eligible",
            criteria=criteria,
        )

    def _evaluate_criteria(
        self, data: dict[str, Any], criteria: list[CriterionDefinition]
    ) -> list[CriterionEvaluation]:
        evaluations: list[CriterionEvaluation] = []
        for criterion in criteria:
            if not criterion.enabled:
                continue
            result = self.rule_factory.evaluate(data, criterion.rule_json)
            evaluations.append(
                CriterionEvaluation(
                    criterion_id=criterion.id,
                    key=criterion.key,
                    outcome=result.outcome,
                    passed=result.passed,
                    severity=criterion.severity,
                    weight=criterion.weight,
                    message=f"{criterion.description}: {result.message}",
                    details={
                        **result.details,
                        "source_reference": criterion.source_reference,
                        "rule": criterion.rule_json,
                    },
                )
            )
        return evaluations

    @staticmethod
    def _program_amount_and_term_criteria(program: ProgramDefinition) -> list[CriterionDefinition]:
        criteria: list[CriterionDefinition] = []
        if program.min_amount is not None or program.max_amount is not None:
            criteria.append(
                CriterionDefinition(
                    key=f"{program.name.lower().replace(' ', '_')}_amount_range",
                    description=f"{program.name} amount range",
                    rule_json={
                        "type": "between_value",
                        "field": "loan_request.amount",
                        "min": program.min_amount,
                        "max": program.max_amount,
                    },
                    source_reference="Program metadata",
                    weight=1,
                )
            )
        if program.max_term_months is not None:
            criteria.append(
                CriterionDefinition(
                    key=f"{program.name.lower().replace(' ', '_')}_max_term",
                    description=f"{program.name} maximum term",
                    rule_json={
                        "type": "conditional",
                        "when": {"type": "min_value", "field": "loan_request.term_months", "min": 1},
                        "then": {
                            "type": "max_value",
                            "field": "loan_request.term_months",
                            "max": program.max_term_months,
                        },
                    },
                    source_reference="Program metadata",
                    weight=0.5,
                )
            )
        return criteria

    @staticmethod
    def _score(criteria: list[CriterionEvaluation]) -> float:
        applicable = [criterion for criterion in criteria if criterion.score_applicable]
        denominator = sum(max(criterion.weight, 0) for criterion in applicable)
        if denominator == 0:
            return 100.0
        numerator = sum(
            max(criterion.weight, 0)
            for criterion in applicable
            if criterion.passed and criterion.outcome != "warn"
        )
        return round(numerator / denominator * 100, 2)

    @staticmethod
    def _summary(
        lender_name: str,
        program: ProgramDefinition | None,
        eligible: bool,
        criteria: list[CriterionEvaluation],
    ) -> str:
        failed = [criterion for criterion in criteria if criterion.required_failure]
        program_name = program.name if program else "No program"
        if eligible:
            warnings = [criterion for criterion in criteria if criterion.outcome == "warn"]
            suffix = f"; {len(warnings)} documentation/preference warnings" if warnings else ""
            return f"{lender_name} matched via {program_name}{suffix}."
        reasons = "; ".join(criterion.key for criterion in failed[:4])
        return f"{lender_name} did not match {program_name}. Failed required criteria: {reasons}."


def lender_policy_from_orm(lender: Any) -> LenderPolicyDefinition:
    lender_level = [
        CriterionDefinition(
            id=criterion.id,
            key=criterion.key,
            description=criterion.description,
            severity=criterion.severity,
            weight=criterion.weight,
            rule_json=criterion.rule_json,
            source_reference=criterion.source_reference,
            enabled=criterion.enabled,
        )
        for criterion in lender.criteria
        if criterion.program_id is None
    ]
    programs = [
        ProgramDefinition(
            id=program.id,
            name=program.name,
            tier=program.tier,
            min_amount=program.min_amount,
            max_amount=program.max_amount,
            max_term_months=program.max_term_months,
            rate_text=program.rate_text,
            metadata_json=program.metadata_json or {},
            criteria=[
                CriterionDefinition(
                    id=criterion.id,
                    key=criterion.key,
                    description=criterion.description,
                    severity=criterion.severity,
                    weight=criterion.weight,
                    rule_json=criterion.rule_json,
                    source_reference=criterion.source_reference,
                    enabled=criterion.enabled,
                )
                for criterion in program.criteria
            ],
        )
        for program in lender.programs
    ]
    return LenderPolicyDefinition(
        id=lender.id,
        name=lender.name,
        active=lender.active,
        version=lender.version,
        contact=lender.contact or {},
        criteria=lender_level,
        programs=programs,
    )
