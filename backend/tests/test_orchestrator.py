import pytest

from app.workflows.orchestrator import LocalWorkflowOrchestrator


def test_evaluate_lenders_parallel_returns_all_results():
    orchestrator = LocalWorkflowOrchestrator(max_workers=2)
    lender_ids = ["lender-a", "lender-b", "lender-c"]
    results = orchestrator.evaluate_lenders_parallel(
        lender_ids, lambda lender_id: {"lender_id": lender_id, "eligible": True}
    )
    assert len(results) == 3
    assert {result["lender_id"] for result in results} == set(lender_ids)


def test_evaluate_lenders_parallel_retries_transient_failures():
    attempts: dict[str, int] = {"lender-a": 0}

    def flaky_evaluator(lender_id: str) -> dict[str, str]:
        attempts[lender_id] += 1
        if attempts[lender_id] == 1:
            raise RuntimeError("temporary failure")
        return {"lender_id": lender_id}

    orchestrator = LocalWorkflowOrchestrator(retries=2, retry_base_seconds=0)
    result = orchestrator.evaluate_lenders_parallel(["lender-a"], flaky_evaluator)[0]
    assert result["lender_id"] == "lender-a"
    assert attempts["lender-a"] == 2


def test_evaluate_lenders_parallel_raises_after_retries_exhausted():
    orchestrator = LocalWorkflowOrchestrator(retries=1, retry_base_seconds=0)

    def always_fail(_lender_id: str) -> None:
        raise ValueError("permanent failure")

    with pytest.raises(ValueError, match="permanent failure"):
        orchestrator.evaluate_lenders_parallel(["lender-a"], always_fail)
