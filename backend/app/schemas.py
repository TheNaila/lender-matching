from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class BusinessBase(BaseModel):
    legal_name: str
    dba: str | None = None
    industry: str
    naics: str | None = None
    state: str = Field(min_length=2, max_length=2)
    years_in_business: float = 0
    annual_revenue: float | None = None
    fleet_size: int | None = None
    ownership_type: str | None = None
    has_physical_location: bool = True


class PersonalGuarantorBase(BaseModel):
    name: str
    ownership_percent: float = 100
    fico_score: int | None = None
    is_homeowner: bool = False
    years_at_residence: float | None = None
    citizenship: str | None = "US"
    has_cdl: bool = False
    cdl_years: float | None = None
    bankruptcies_discharged_years_ago: float | None = None
    has_judgments: bool = False
    has_foreclosures: bool = False
    has_repossessions: bool = False
    has_tax_liens: bool = False
    collections_or_chargeoffs_last_3_years: bool = False


class BusinessCreditBase(BaseModel):
    paynet_score: int | None = None
    comparable_credit_amount: float = 0
    clean_payment_months: int = 0
    revolving_available_percent: float | None = None
    has_recent_default: bool = False


class LoanRequestBase(BaseModel):
    amount: float
    term_months: int | None = None
    purpose: str | None = None
    private_party_sale: bool = False
    sale_leaseback: bool = False
    refinance: bool = False
    soft_cost_percent: float = 0
    broker_points: float = 0


class EquipmentDetailsBase(BaseModel):
    equipment_type: str
    category: str
    model_year: int | None = None
    mileage: int | None = None
    titled_asset: bool = False
    condition: str | None = None
    essential_use: bool = True
    medical_license_type: str | None = None


class ApplicationCreate(BaseModel):
    status: str = "draft"
    business: BusinessBase
    guarantors: list[PersonalGuarantorBase]
    business_credit: BusinessCreditBase
    loan_request: LoanRequestBase
    equipment: EquipmentDetailsBase


class ApplicationUpdate(ApplicationCreate):
    pass


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BusinessRead(BusinessBase, ORMBase):
    id: str


class PersonalGuarantorRead(PersonalGuarantorBase, ORMBase):
    id: str


class BusinessCreditRead(BusinessCreditBase, ORMBase):
    id: str


class LoanRequestRead(LoanRequestBase, ORMBase):
    id: str


class EquipmentDetailsRead(EquipmentDetailsBase, ORMBase):
    id: str


class ApplicationRead(ORMBase):
    id: str
    status: str
    created_at: datetime
    updated_at: datetime
    business: BusinessRead
    guarantors: list[PersonalGuarantorRead]
    business_credit: BusinessCreditRead
    loan_request: LoanRequestRead
    equipment: EquipmentDetailsRead


class PolicyCriterionBase(BaseModel):
    key: str
    description: str
    severity: str = "required"
    weight: float = 1
    rule_json: dict[str, Any]
    source_reference: str | None = None
    enabled: bool = True


class PolicyCriterionRead(PolicyCriterionBase, ORMBase):
    id: str
    program_id: str | None = None


class LenderProgramBase(BaseModel):
    name: str
    tier: str | None = None
    min_amount: float | None = None
    max_amount: float | None = None
    max_term_months: int | None = None
    rate_text: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    criteria: list[PolicyCriterionBase] = Field(default_factory=list)


class LenderProgramRead(LenderProgramBase, ORMBase):
    id: str
    criteria: list[PolicyCriterionRead] = Field(default_factory=list)


class LenderBase(BaseModel):
    name: str
    contact: dict[str, Any] = Field(default_factory=dict)
    active: bool = True
    version: str = "2025"
    criteria: list[PolicyCriterionBase] = Field(default_factory=list)
    programs: list[LenderProgramBase] = Field(default_factory=list)


class LenderCreate(LenderBase):
    pass


class LenderUpdate(LenderBase):
    pass


class LenderRead(LenderBase, ORMBase):
    id: str
    criteria: list[PolicyCriterionRead] = Field(default_factory=list)
    programs: list[LenderProgramRead] = Field(default_factory=list)


class UnderwritingRunCreate(BaseModel):
    application_id: str


class CriterionEvaluationResultRead(ORMBase):
    id: str
    criterion_id: str | None = None
    key: str
    outcome: str
    passed: bool
    severity: str
    weight: float
    message: str
    details_json: dict[str, Any]


class MatchResultRead(ORMBase):
    id: str
    lender_id: str
    program_id: str | None = None
    status: str
    eligible: bool
    fit_score: float
    summary: str
    criterion_results: list[CriterionEvaluationResultRead] = Field(default_factory=list)


class UnderwritingRunRead(ORMBase):
    id: str
    application_id: str
    status: str
    started_at: datetime
    completed_at: datetime | None = None
    error: str | None = None
    match_results: list[MatchResultRead] = Field(default_factory=list)
