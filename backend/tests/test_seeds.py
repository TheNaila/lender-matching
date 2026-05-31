from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.domain.application import ApplicationSnapshot
from app.policies.engine import PolicyEngine, lender_policy_from_orm
from app.seeds.lender_policies import get_seed_lenders
from app.services.lenders import LenderService
from tests.conftest import make_application_payload


def test_seed_lenders_load_without_validation_errors():
    seed_lenders = get_seed_lenders()
    assert len(seed_lenders) >= 5
    for lender in seed_lenders:
        assert lender.name
        assert lender.programs or lender.criteria


def test_seed_lenders_evaluate_against_sample_application():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)

    with session() as db:
        LenderService(db).seed_default_lenders()
        lenders = LenderService(db).list_lenders(active_only=True)
        assert len(lenders) == len(get_seed_lenders())

        application = ApplicationSnapshot(
            **{
                key: value
                for key, value in make_application_payload().items()
                if key != "status"
            }
        )
        engine_evaluator = PolicyEngine()
        evaluations = [
            engine_evaluator.evaluate_lender(application, lender_policy_from_orm(lender))
            for lender in lenders
        ]

    assert len(evaluations) == len(lenders)
    assert all(evaluation.summary for evaluation in evaluations)
    assert any(evaluation.eligible for evaluation in evaluations)
