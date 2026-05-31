"""Core lender matching primitives.

The module intentionally has no third-party dependencies so that it can be
used by small services, scripts, and tests without installation overhead.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import pow
from typing import Iterable, Sequence


MIN_CREDIT_SCORE = 300
MAX_CREDIT_SCORE = 850


@dataclass(frozen=True)
class BorrowerRequest:
    """A borrower's desired loan and financial profile."""

    loan_amount: float
    credit_score: int
    state: str
    purpose: str
    term_months: int = 60
    annual_income: float | None = None
    monthly_debt: float = 0.0
    max_apr: float | None = None

    def __post_init__(self) -> None:
        if self.loan_amount <= 0:
            raise ValueError("loan_amount must be greater than 0")
        if not MIN_CREDIT_SCORE <= self.credit_score <= MAX_CREDIT_SCORE:
            raise ValueError("credit_score must be between 300 and 850")
        if not self.state or not self.state.strip():
            raise ValueError("state is required")
        if not self.purpose or not self.purpose.strip():
            raise ValueError("purpose is required")
        if self.term_months <= 0:
            raise ValueError("term_months must be greater than 0")
        if self.annual_income is not None and self.annual_income <= 0:
            raise ValueError("annual_income must be greater than 0 when provided")
        if self.monthly_debt < 0:
            raise ValueError("monthly_debt cannot be negative")
        if self.max_apr is not None and self.max_apr <= 0:
            raise ValueError("max_apr must be greater than 0 when provided")

    @property
    def state_code(self) -> str:
        return self.state.strip().upper()

    @property
    def normalized_purpose(self) -> str:
        return self.purpose.strip().lower()

    @property
    def debt_to_income_ratio(self) -> float | None:
        if self.annual_income is None:
            return None
        monthly_income = self.annual_income / 12
        return self.monthly_debt / monthly_income


@dataclass(frozen=True)
class Lender:
    """A lender's eligibility rules and pricing inputs."""

    id: str
    name: str
    min_credit_score: int
    min_loan_amount: float
    max_loan_amount: float
    base_apr: float
    states: Sequence[str] | None = None
    purposes: Sequence[str] | None = None
    terms_months: Sequence[int] | None = None
    max_debt_to_income_ratio: float | None = None
    priority: int = 0
    active: bool = True

    def __post_init__(self) -> None:
        if not self.id or not self.id.strip():
            raise ValueError("id is required")
        if not self.name or not self.name.strip():
            raise ValueError("name is required")
        if not MIN_CREDIT_SCORE <= self.min_credit_score <= MAX_CREDIT_SCORE:
            raise ValueError("min_credit_score must be between 300 and 850")
        if self.min_loan_amount <= 0:
            raise ValueError("min_loan_amount must be greater than 0")
        if self.max_loan_amount <= 0:
            raise ValueError("max_loan_amount must be greater than 0")
        if self.min_loan_amount > self.max_loan_amount:
            raise ValueError("min_loan_amount cannot exceed max_loan_amount")
        if self.base_apr <= 0:
            raise ValueError("base_apr must be greater than 0")
        if self.max_debt_to_income_ratio is not None and self.max_debt_to_income_ratio <= 0:
            raise ValueError("max_debt_to_income_ratio must be greater than 0 when provided")
        if self.terms_months is not None and any(term <= 0 for term in self.terms_months):
            raise ValueError("terms_months must contain only positive values")

    @property
    def state_codes(self) -> set[str] | None:
        if not self.states:
            return None
        return {state.strip().upper() for state in self.states if state.strip()}

    @property
    def normalized_purposes(self) -> set[str] | None:
        if not self.purposes:
            return None
        return {purpose.strip().lower() for purpose in self.purposes if purpose.strip()}


@dataclass(frozen=True)
class MatchResult:
    """An eligible lender and its calculated ranking details."""

    lender: Lender
    apr: float
    monthly_payment: float
    score: float


def match_lenders(
    request: BorrowerRequest,
    lenders: Iterable[Lender],
    *,
    limit: int | None = None,
) -> list[MatchResult]:
    """Return eligible lenders sorted by best fit for the borrower.

    The ranking favors lower APRs, larger credit-score margins, closer loan
    amount fit within the lender's range, and explicit lender priority.
    """

    if limit is not None and limit < 0:
        raise ValueError("limit cannot be negative")

    matches = [_build_match(request, lender) for lender in lenders if _is_eligible(request, lender)]
    matches.sort(
        key=lambda match: (
            -match.score,
            match.apr,
            -match.lender.priority,
            match.lender.name.lower(),
            match.lender.id,
        )
    )
    return matches if limit is None else matches[:limit]


def _is_eligible(request: BorrowerRequest, lender: Lender) -> bool:
    if not lender.active:
        return False
    if request.credit_score < lender.min_credit_score:
        return False
    if not lender.min_loan_amount <= request.loan_amount <= lender.max_loan_amount:
        return False
    if lender.state_codes is not None and request.state_code not in lender.state_codes:
        return False
    if lender.normalized_purposes is not None and request.normalized_purpose not in lender.normalized_purposes:
        return False
    if lender.terms_months is not None and request.term_months not in set(lender.terms_months):
        return False
    if request.max_apr is not None and lender.base_apr > request.max_apr:
        return False
    if lender.max_debt_to_income_ratio is not None:
        debt_to_income_ratio = request.debt_to_income_ratio
        if debt_to_income_ratio is not None and debt_to_income_ratio > lender.max_debt_to_income_ratio:
            return False
    return True


def _build_match(request: BorrowerRequest, lender: Lender) -> MatchResult:
    apr = lender.base_apr
    return MatchResult(
        lender=lender,
        apr=apr,
        monthly_payment=_monthly_payment(request.loan_amount, apr, request.term_months),
        score=_score(request, lender),
    )


def _score(request: BorrowerRequest, lender: Lender) -> float:
    credit_margin = min(request.credit_score - lender.min_credit_score, 200) / 200
    apr_score = max(0.0, (50 - lender.base_apr) / 50)

    amount_span = lender.max_loan_amount - lender.min_loan_amount
    if amount_span == 0:
        amount_score = 1.0
    else:
        midpoint = lender.min_loan_amount + (amount_span / 2)
        amount_score = 1 - min(abs(request.loan_amount - midpoint) / (amount_span / 2), 1)

    priority_score = min(max(lender.priority, 0), 10) / 10
    return round((credit_margin * 35) + (apr_score * 35) + (amount_score * 20) + (priority_score * 10), 4)


def _monthly_payment(principal: float, apr: float, term_months: int) -> float:
    monthly_rate = apr / 100 / 12
    if monthly_rate == 0:
        payment = principal / term_months
    else:
        payment = principal * (monthly_rate * pow(1 + monthly_rate, term_months)) / (
            pow(1 + monthly_rate, term_months) - 1
        )
    return round(payment, 2)
