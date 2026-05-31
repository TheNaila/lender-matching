from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Callable, Protocol, TypeVar

T = TypeVar("T")


class WorkflowOrchestrator(Protocol):
    def evaluate_lenders_parallel(
        self, lender_ids: list[str], evaluator: Callable[[str], T]
    ) -> list[T]:
        ...


@dataclass
class LocalWorkflowOrchestrator:
    max_workers: int = 8
    retries: int = 2
    retry_base_seconds: float = 0.1

    def evaluate_lenders_parallel(
        self, lender_ids: list[str], evaluator: Callable[[str], T]
    ) -> list[T]:
        results: list[T] = []
        with ThreadPoolExecutor(max_workers=min(self.max_workers, max(len(lender_ids), 1))) as executor:
            futures = {
                executor.submit(self._with_retry, evaluator, lender_id): lender_id
                for lender_id in lender_ids
            }
            for future in as_completed(futures):
                results.append(future.result())
        return results

    def _with_retry(self, evaluator: Callable[[str], T], lender_id: str) -> T:
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                return evaluator(lender_id)
            except Exception as exc:  # pragma: no cover - defensive retry boundary
                last_error = exc
                if attempt < self.retries:
                    time.sleep(self.retry_base_seconds * (2**attempt))
        assert last_error is not None
        raise last_error
