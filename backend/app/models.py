import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def new_id() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(UTC)


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    status: Mapped[str] = mapped_column(String, default="draft", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)

    business: Mapped["Business"] = relationship(
        back_populates="application", cascade="all, delete-orphan", uselist=False
    )
    guarantors: Mapped[list["PersonalGuarantor"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    business_credit: Mapped["BusinessCredit"] = relationship(
        back_populates="application", cascade="all, delete-orphan", uselist=False
    )
    loan_request: Mapped["LoanRequest"] = relationship(
        back_populates="application", cascade="all, delete-orphan", uselist=False
    )
    equipment: Mapped["EquipmentDetails"] = relationship(
        back_populates="application", cascade="all, delete-orphan", uselist=False
    )
    underwriting_runs: Mapped[list["UnderwritingRun"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class Business(Base):
    __tablename__ = "businesses"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True
    )
    legal_name: Mapped[str] = mapped_column(String, nullable=False)
    dba: Mapped[str | None] = mapped_column(String, nullable=True)
    industry: Mapped[str] = mapped_column(String, nullable=False)
    naics: Mapped[str | None] = mapped_column(String, nullable=True)
    state: Mapped[str] = mapped_column(String, nullable=False)
    years_in_business: Mapped[float] = mapped_column(Float, default=0)
    annual_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    fleet_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ownership_type: Mapped[str | None] = mapped_column(String, nullable=True)
    has_physical_location: Mapped[bool] = mapped_column(Boolean, default=True)

    application: Mapped[Application] = relationship(back_populates="business")


class PersonalGuarantor(Base):
    __tablename__ = "personal_guarantors"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    ownership_percent: Mapped[float] = mapped_column(Float, default=100)
    fico_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_homeowner: Mapped[bool] = mapped_column(Boolean, default=False)
    years_at_residence: Mapped[float | None] = mapped_column(Float, nullable=True)
    citizenship: Mapped[str | None] = mapped_column(String, nullable=True)
    has_cdl: Mapped[bool] = mapped_column(Boolean, default=False)
    cdl_years: Mapped[float | None] = mapped_column(Float, nullable=True)
    bankruptcies_discharged_years_ago: Mapped[float | None] = mapped_column(Float, nullable=True)
    has_judgments: Mapped[bool] = mapped_column(Boolean, default=False)
    has_foreclosures: Mapped[bool] = mapped_column(Boolean, default=False)
    has_repossessions: Mapped[bool] = mapped_column(Boolean, default=False)
    has_tax_liens: Mapped[bool] = mapped_column(Boolean, default=False)
    collections_or_chargeoffs_last_3_years: Mapped[bool] = mapped_column(Boolean, default=False)

    application: Mapped[Application] = relationship(back_populates="guarantors")


class BusinessCredit(Base):
    __tablename__ = "business_credit"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True
    )
    paynet_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comparable_credit_amount: Mapped[float] = mapped_column(Float, default=0)
    clean_payment_months: Mapped[int] = mapped_column(Integer, default=0)
    revolving_available_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    has_recent_default: Mapped[bool] = mapped_column(Boolean, default=False)

    application: Mapped[Application] = relationship(back_populates="business_credit")


class LoanRequest(Base):
    __tablename__ = "loan_requests"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True
    )
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    term_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    purpose: Mapped[str | None] = mapped_column(String, nullable=True)
    private_party_sale: Mapped[bool] = mapped_column(Boolean, default=False)
    sale_leaseback: Mapped[bool] = mapped_column(Boolean, default=False)
    refinance: Mapped[bool] = mapped_column(Boolean, default=False)
    soft_cost_percent: Mapped[float] = mapped_column(Float, default=0)
    broker_points: Mapped[float] = mapped_column(Float, default=0)

    application: Mapped[Application] = relationship(back_populates="loan_request")


class EquipmentDetails(Base):
    __tablename__ = "equipment_details"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True
    )
    equipment_type: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String, nullable=False)
    model_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mileage: Mapped[int | None] = mapped_column(Integer, nullable=True)
    titled_asset: Mapped[bool] = mapped_column(Boolean, default=False)
    condition: Mapped[str | None] = mapped_column(String, nullable=True)
    essential_use: Mapped[bool] = mapped_column(Boolean, default=True)
    medical_license_type: Mapped[str | None] = mapped_column(String, nullable=True)

    application: Mapped[Application] = relationship(back_populates="equipment")


class Lender(Base):
    __tablename__ = "lenders"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    contact: Mapped[dict] = mapped_column(JSON, default=dict)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[str] = mapped_column(String, default="2025")

    programs: Mapped[list["LenderProgram"]] = relationship(
        back_populates="lender", cascade="all, delete-orphan"
    )
    criteria: Mapped[list["PolicyCriterion"]] = relationship(
        back_populates="lender", cascade="all, delete-orphan"
    )


class LenderProgram(Base):
    __tablename__ = "lender_programs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    lender_id: Mapped[str] = mapped_column(ForeignKey("lenders.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    tier: Mapped[str | None] = mapped_column(String, nullable=True)
    min_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_term_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rate_text: Mapped[str | None] = mapped_column(String, nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)

    lender: Mapped[Lender] = relationship(back_populates="programs")
    criteria: Mapped[list["PolicyCriterion"]] = relationship(
        back_populates="program", cascade="all, delete-orphan"
    )


class PolicyCriterion(Base):
    __tablename__ = "policy_criteria"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    lender_id: Mapped[str] = mapped_column(ForeignKey("lenders.id", ondelete="CASCADE"))
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("lender_programs.id", ondelete="CASCADE"), nullable=True
    )
    key: Mapped[str] = mapped_column(String, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String, default="required")
    weight: Mapped[float] = mapped_column(Float, default=1)
    rule_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    source_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    lender: Mapped[Lender] = relationship(back_populates="criteria")
    program: Mapped[LenderProgram | None] = relationship(back_populates="criteria")


class UnderwritingRun(Base):
    __tablename__ = "underwriting_runs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String, default="queued", index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    application: Mapped[Application] = relationship(back_populates="underwriting_runs")
    match_results: Mapped[list["MatchResult"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class MatchResult(Base):
    __tablename__ = "match_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    run_id: Mapped[str] = mapped_column(ForeignKey("underwriting_runs.id", ondelete="CASCADE"))
    lender_id: Mapped[str] = mapped_column(ForeignKey("lenders.id", ondelete="CASCADE"))
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("lender_programs.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String, default="evaluated")
    eligible: Mapped[bool] = mapped_column(Boolean, default=False)
    fit_score: Mapped[float] = mapped_column(Float, default=0)
    summary: Mapped[str] = mapped_column(Text, default="")

    run: Mapped[UnderwritingRun] = relationship(back_populates="match_results")
    lender: Mapped[Lender] = relationship()
    program: Mapped[LenderProgram | None] = relationship()
    criterion_results: Mapped[list["CriterionEvaluationResult"]] = relationship(
        back_populates="match_result", cascade="all, delete-orphan"
    )


class CriterionEvaluationResult(Base):
    __tablename__ = "criterion_evaluation_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    match_result_id: Mapped[str] = mapped_column(
        ForeignKey("match_results.id", ondelete="CASCADE")
    )
    criterion_id: Mapped[str | None] = mapped_column(
        ForeignKey("policy_criteria.id", ondelete="SET NULL"), nullable=True
    )
    key: Mapped[str] = mapped_column(String, nullable=False)
    outcome: Mapped[str] = mapped_column(String, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    severity: Mapped[str] = mapped_column(String, default="required")
    weight: Mapped[float] = mapped_column(Float, default=1)
    message: Mapped[str] = mapped_column(Text, default="")
    details_json: Mapped[dict] = mapped_column(JSON, default=dict)

    match_result: Mapped[MatchResult] = relationship(back_populates="criterion_results")
    criterion: Mapped[PolicyCriterion | None] = relationship()
