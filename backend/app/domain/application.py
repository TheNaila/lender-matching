from pydantic import BaseModel, ConfigDict


class BusinessSnapshot(BaseModel):
    legal_name: str
    dba: str | None = None
    industry: str
    naics: str | None = None
    state: str
    years_in_business: float = 0
    annual_revenue: float | None = None
    fleet_size: int | None = None
    ownership_type: str | None = None
    has_physical_location: bool = True


class PersonalGuarantorSnapshot(BaseModel):
    name: str
    ownership_percent: float = 100
    fico_score: int | None = None
    is_homeowner: bool = False
    years_at_residence: float | None = None
    citizenship: str | None = None
    has_cdl: bool = False
    cdl_years: float | None = None
    bankruptcies_discharged_years_ago: float | None = None
    has_judgments: bool = False
    has_foreclosures: bool = False
    has_repossessions: bool = False
    has_tax_liens: bool = False
    collections_or_chargeoffs_last_3_years: bool = False


class BusinessCreditSnapshot(BaseModel):
    paynet_score: int | None = None
    comparable_credit_amount: float = 0
    clean_payment_months: int = 0
    revolving_available_percent: float | None = None
    has_recent_default: bool = False


class LoanRequestSnapshot(BaseModel):
    amount: float
    term_months: int | None = None
    purpose: str | None = None
    private_party_sale: bool = False
    sale_leaseback: bool = False
    refinance: bool = False
    soft_cost_percent: float = 0
    broker_points: float = 0


class EquipmentSnapshot(BaseModel):
    equipment_type: str
    category: str
    model_year: int | None = None
    mileage: int | None = None
    titled_asset: bool = False
    condition: str | None = None
    essential_use: bool = True
    medical_license_type: str | None = None


class ApplicationSnapshot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str | None = None
    business: BusinessSnapshot
    guarantors: list[PersonalGuarantorSnapshot]
    business_credit: BusinessCreditSnapshot
    loan_request: LoanRequestSnapshot
    equipment: EquipmentSnapshot

    @classmethod
    def from_orm_application(cls, application: object) -> "ApplicationSnapshot":
        return cls(
            id=getattr(application, "id", None),
            business=BusinessSnapshot.model_validate(application.business, from_attributes=True),
            guarantors=[
                PersonalGuarantorSnapshot.model_validate(item, from_attributes=True)
                for item in application.guarantors
            ],
            business_credit=BusinessCreditSnapshot.model_validate(
                application.business_credit, from_attributes=True
            ),
            loan_request=LoanRequestSnapshot.model_validate(
                application.loan_request, from_attributes=True
            ),
            equipment=EquipmentSnapshot.model_validate(application.equipment, from_attributes=True),
        )
