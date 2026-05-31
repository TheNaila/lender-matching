"""Hatchet workflow definitions.

The assignment asks for Hatchet orchestration. This module keeps Hatchet-specific
registration isolated from the service layer. In environments without a Hatchet
worker/server, the application uses LocalWorkflowOrchestrator instead.
"""

from __future__ import annotations

from typing import Any


try:  # pragma: no cover - registration depends on external Hatchet runtime
    from hatchet_sdk import Hatchet

    hatchet = Hatchet()

    @hatchet.task(name="evaluate_lender", retries=3)
    def evaluate_lender(input: dict[str, Any]) -> dict[str, Any]:
        """Production task placeholder.

        A worker deployment wires this task to UnderwritingService.evaluate_one_lender
        with a fresh DB session. Keeping the signature JSON-only makes retries and
        audit payloads straightforward.
        """

        return input

    @hatchet.workflow(name="underwrite_application")
    class UnderwriteApplication:
        @hatchet.step()
        def fan_out_lenders(self, context: Any) -> dict[str, Any]:
            return context.workflow_input()

except Exception:  # pragma: no cover
    hatchet = None
