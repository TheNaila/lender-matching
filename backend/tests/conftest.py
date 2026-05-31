from collections.abc import Generator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes import router
from app.core.database import Base, get_db
from app.services.lenders import LenderService


def make_application_payload(**overrides):
    payload = {
        "status": "submitted",
        "business": {
            "legal_name": "API Test LLC",
            "industry": "Construction",
            "state": "TX",
            "years_in_business": 6,
            "annual_revenue": 2500000,
            "fleet_size": 5,
            "has_physical_location": True,
        },
        "guarantors": [
            {
                "name": "Owner",
                "ownership_percent": 100,
                "fico_score": 725,
                "is_homeowner": True,
                "years_at_residence": 5,
                "citizenship": "US",
                "has_cdl": False,
                "cdl_years": None,
                "bankruptcies_discharged_years_ago": None,
                "has_judgments": False,
                "has_foreclosures": False,
                "has_repossessions": False,
                "has_tax_liens": False,
                "collections_or_chargeoffs_last_3_years": False,
            }
        ],
        "business_credit": {
            "paynet_score": 680,
            "comparable_credit_amount": 150000,
            "clean_payment_months": 24,
            "revolving_available_percent": 60,
            "has_recent_default": False,
        },
        "loan_request": {
            "amount": 90000,
            "term_months": 60,
            "purpose": "Equipment purchase",
            "private_party_sale": False,
            "sale_leaseback": False,
            "refinance": False,
            "soft_cost_percent": 5,
            "broker_points": 6,
        },
        "equipment": {
            "equipment_type": "Excavator",
            "category": "Construction Equipment",
            "model_year": 2022,
            "mileage": None,
            "titled_asset": False,
            "condition": "Used",
            "essential_use": True,
            "medical_license_type": None,
        },
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def api_client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)

    with testing_session() as db:
        LenderService(db).seed_default_lenders()

    def override_db() -> Generator[Session, None, None]:
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client
