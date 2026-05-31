from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.domain.application import ApplicationSnapshot
from app.policies.engine import LenderEvaluation, PolicyEngine, lender_policy_from_orm
from app.repositories import ApplicationRepository, LenderRepository, UnderwritingRepository
from app.workflows.orchestrator import LocalWorkflowOrchestrator, WorkflowOrchestrator


class UnderwritingService:
    def __init__(
        self,
        db: Session,
        engine: PolicyEngine | None = None,
        orchestrator: WorkflowOrchestrator | None = None,
    ):
        self.db = db
        self.applications = ApplicationRepository(db)
        self.lenders = LenderRepository(db)
        self.underwriting = UnderwritingRepository(db)
        self.engine = engine or PolicyEngine()
        self.orchestrator = orchestrator or LocalWorkflowOrchestrator()

    def initiate_run(self, application_id: str):
        application = self.applications.get(application_id)
        if application is None:
            raise HTTPException(status_code=404, detail="Application not found")
        run = self.underwriting.create_run(application_id)
        self.execute_run(run.id)
        return self.underwriting.get_run(run.id) or run

    def get_run(self, run_id: str):
        run = self.underwriting.get_run(run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="Underwriting run not found")
        return run

    def execute_run(self, run_id: str) -> None:
        run = self.get_run(run_id)
        application = self.applications.get(run.application_id)
        if application is None:
            raise HTTPException(status_code=404, detail="Application not found")
        active_lenders = self.lenders.list(active_only=True)
        lender_policies = {lender.id: lender_policy_from_orm(lender) for lender in active_lenders}
        snapshot = ApplicationSnapshot.from_orm_application(application)

        run.status = "running"
        run.started_at = datetime.now(UTC)
        run.error = None
        self.underwriting.clear_results(run)
        self.db.commit()

        try:
            evaluations = self.orchestrator.evaluate_lenders_parallel(
                list(lender_policies.keys()),
                lambda lender_id: self.engine.evaluate_lender(snapshot, lender_policies[lender_id]),
            )
            self._persist_evaluations(run.id, evaluations)
            run.status = "completed"
            run.completed_at = datetime.now(UTC)
            self.db.commit()
        except Exception as exc:
            run.status = "failed"
            run.error = str(exc)
            run.completed_at = datetime.now(UTC)
            self.db.commit()
            raise

    def _persist_evaluations(self, run_id: str, evaluations: list[LenderEvaluation]) -> None:
        for evaluation in evaluations:
            self.underwriting.save_match_result(
                run_id=run_id,
                lender_id=evaluation.lender.id or "",
                program_id=evaluation.selected_program.id if evaluation.selected_program else None,
                eligible=evaluation.eligible,
                fit_score=evaluation.fit_score,
                summary=evaluation.summary,
                criteria=[
                    {
                        "criterion_id": criterion.criterion_id,
                        "key": criterion.key,
                        "outcome": criterion.outcome,
                        "passed": criterion.passed,
                        "severity": criterion.severity,
                        "weight": criterion.weight,
                        "message": criterion.message,
                        "details_json": criterion.details,
                    }
                    for criterion in evaluation.criteria
                ],
            )
