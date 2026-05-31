from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import models
from app.schemas import ApplicationCreate, LenderCreate


class ApplicationRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> list[models.Application]:
        return list(
            self.db.scalars(
                select(models.Application)
                .options(
                    selectinload(models.Application.business),
                    selectinload(models.Application.guarantors),
                    selectinload(models.Application.business_credit),
                    selectinload(models.Application.loan_request),
                    selectinload(models.Application.equipment),
                )
                .order_by(models.Application.created_at.desc())
            )
        )

    def get(self, application_id: str) -> models.Application | None:
        return self.db.scalar(
            select(models.Application)
            .where(models.Application.id == application_id)
            .options(
                selectinload(models.Application.business),
                selectinload(models.Application.guarantors),
                selectinload(models.Application.business_credit),
                selectinload(models.Application.loan_request),
                selectinload(models.Application.equipment),
            )
        )

    def create(self, payload: ApplicationCreate) -> models.Application:
        application = models.Application(status=payload.status)
        application.business = models.Business(**payload.business.model_dump())
        application.guarantors = [
            models.PersonalGuarantor(**item.model_dump()) for item in payload.guarantors
        ]
        application.business_credit = models.BusinessCredit(
            **payload.business_credit.model_dump()
        )
        application.loan_request = models.LoanRequest(**payload.loan_request.model_dump())
        application.equipment = models.EquipmentDetails(**payload.equipment.model_dump())
        self.db.add(application)
        self.db.commit()
        self.db.refresh(application)
        return self.get(application.id) or application

    def update(self, application: models.Application, payload: ApplicationCreate) -> models.Application:
        application.status = payload.status
        self._apply(application.business, payload.business.model_dump())
        application.guarantors.clear()
        application.guarantors.extend(
            [models.PersonalGuarantor(**item.model_dump()) for item in payload.guarantors]
        )
        self._apply(application.business_credit, payload.business_credit.model_dump())
        self._apply(application.loan_request, payload.loan_request.model_dump())
        self._apply(application.equipment, payload.equipment.model_dump())
        self.db.commit()
        self.db.refresh(application)
        return self.get(application.id) or application

    def delete(self, application: models.Application) -> None:
        self.db.delete(application)
        self.db.commit()

    @staticmethod
    def _apply(target: object, values: dict) -> None:
        for key, value in values.items():
            setattr(target, key, value)


class LenderRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self, active_only: bool = False) -> list[models.Lender]:
        statement = (
            select(models.Lender)
            .options(
                selectinload(models.Lender.criteria),
                selectinload(models.Lender.programs).selectinload(models.LenderProgram.criteria),
            )
            .order_by(models.Lender.name)
        )
        if active_only:
            statement = statement.where(models.Lender.active.is_(True))
        return list(self.db.scalars(statement))

    def get(self, lender_id: str) -> models.Lender | None:
        return self.db.scalar(
            select(models.Lender)
            .where(models.Lender.id == lender_id)
            .options(
                selectinload(models.Lender.criteria),
                selectinload(models.Lender.programs).selectinload(models.LenderProgram.criteria),
            )
        )

    def get_by_name(self, name: str) -> models.Lender | None:
        return self.db.scalar(select(models.Lender).where(models.Lender.name == name))

    def create(self, payload: LenderCreate) -> models.Lender:
        lender = models.Lender(
            name=payload.name,
            contact=payload.contact,
            active=payload.active,
            version=payload.version,
        )
        lender.criteria = [
            models.PolicyCriterion(**criterion.model_dump()) for criterion in payload.criteria
        ]
        for program_payload in payload.programs:
            program_data = program_payload.model_dump(exclude={"criteria"})
            program = models.LenderProgram(**program_data)
            for criterion_payload in program_payload.criteria:
                criterion = models.PolicyCriterion(**criterion_payload.model_dump())
                criterion.lender = lender
                program.criteria.append(criterion)
            lender.programs.append(program)
        self.db.add(lender)
        self.db.commit()
        self.db.refresh(lender)
        return self.get(lender.id) or lender

    def replace(self, lender: models.Lender, payload: LenderCreate) -> models.Lender:
        lender.name = payload.name
        lender.contact = payload.contact
        lender.active = payload.active
        lender.version = payload.version
        lender.criteria.clear()
        lender.programs.clear()
        self.db.flush()
        lender.criteria = [
            models.PolicyCriterion(**criterion.model_dump()) for criterion in payload.criteria
        ]
        for program_payload in payload.programs:
            program_data = program_payload.model_dump(exclude={"criteria"})
            program = models.LenderProgram(**program_data)
            for criterion_payload in program_payload.criteria:
                criterion = models.PolicyCriterion(**criterion_payload.model_dump())
                criterion.lender = lender
                program.criteria.append(criterion)
            lender.programs.append(program)
        self.db.commit()
        self.db.refresh(lender)
        return self.get(lender.id) or lender

    def delete(self, lender: models.Lender) -> None:
        self.db.delete(lender)
        self.db.commit()

    def seed_if_missing(self, payloads: list[LenderCreate]) -> None:
        for payload in payloads:
            if self.get_by_name(payload.name) is None:
                self.create(payload)


class UnderwritingRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_run(self, application_id: str) -> models.UnderwritingRun:
        run = models.UnderwritingRun(application_id=application_id, status="queued")
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def get_run(self, run_id: str) -> models.UnderwritingRun | None:
        return self.db.scalar(
            select(models.UnderwritingRun)
            .where(models.UnderwritingRun.id == run_id)
            .options(
                selectinload(models.UnderwritingRun.match_results)
                .selectinload(models.MatchResult.criterion_results)
            )
        )

    def clear_results(self, run: models.UnderwritingRun) -> None:
        run.match_results.clear()
        self.db.flush()

    def save_match_result(
        self,
        run_id: str,
        lender_id: str,
        program_id: str | None,
        eligible: bool,
        fit_score: float,
        summary: str,
        criteria: list[dict],
    ) -> models.MatchResult:
        result = models.MatchResult(
            run_id=run_id,
            lender_id=lender_id,
            program_id=program_id,
            eligible=eligible,
            fit_score=fit_score,
            summary=summary,
            status="matched" if eligible else "unmatched",
        )
        result.criterion_results = [
            models.CriterionEvaluationResult(**criterion) for criterion in criteria
        ]
        self.db.add(result)
        self.db.flush()
        return result
