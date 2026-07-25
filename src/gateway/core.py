"""The governance gateway: ties policy, environment, and decision records together.

This is the component the MCP server layer calls. It is deliberately free of
any MCP-specific code so it can be tested directly.
"""

from __future__ import annotations

from pathlib import Path

from gateway.environment import SimulatedEnvironment
from gateway.models import (
    ActionRequest,
    ActionType,
    Decision,
    PolicyResult,
)
from gateway.policy import PolicyEngine
from gateway.records import DecisionLog, DecisionRecord, build_record


class GatewayError(Exception):
    """Raised for malformed requests, distinct from a policy block."""


class GovernanceGateway:
    """Governed action: evaluate policy, act only if allowed, always record."""

    def __init__(self, log_path: Path | None = None) -> None:
        self.env = SimulatedEnvironment()
        self.policy = PolicyEngine()
        self.log = DecisionLog(log_path)

    # --- reads ------------------------------------------------------------

    def list_services(self) -> list[dict]:
        return [s.snapshot() for s in self.env.list_services()]

    def get_service(self, service_id: str) -> dict:
        svc = self.env.get(service_id)
        if svc is None:
            raise GatewayError(f"Unknown service: {service_id}")
        return svc.snapshot()

    def evaluate_action(self, request: ActionRequest) -> PolicyResult:
        """Dry run. Evaluate policy without executing or recording."""
        svc = self.env.get(request.service_id)
        if svc is None:
            raise GatewayError(f"Unknown service: {request.service_id}")
        return self.policy.evaluate(request, svc)

    def get_policy(self) -> list[dict[str, str]]:
        return self.policy.describe_rules()

    def get_decision_record(self, record_id: str) -> dict | None:
        record = self.log.get(record_id)
        return _record_to_dict(record) if record else None

    def list_decision_records(self) -> list[dict]:
        return [_record_to_dict(r) for r in self.log.all()]

    def verify_log(self) -> dict:
        verified, tampered = self.log.verify_all()
        return {"verified": verified, "tampered": tampered}

    # --- the governed write path -----------------------------------------

    def request_action(self, request: ActionRequest) -> dict:
        """The heart of the gateway.

        Evaluate policy. If blocked, record the block and change nothing. If
        allowed, execute against the simulated environment and record the
        outcome. Either way a decision record is produced.
        """
        svc = self.env.get(request.service_id)
        if svc is None:
            raise GatewayError(f"Unknown service: {request.service_id}")

        # Capture input state BEFORE any mutation, so the record reflects the
        # world the policy actually evaluated -- not the world after execution.
        input_state = svc.snapshot()
        policy_result = self.policy.evaluate(request, svc)

        if policy_result.decision is Decision.BLOCKED:
            outcome = "No change made. " + policy_result.summary()
            record = build_record(
                request, input_state, policy_result, outcome, self.log.next_sequence
            )
            self.log.append(record)
            return {
                "decision": "blocked",
                "outcome": outcome,
                "blocking_rules": [
                    {"rule_id": r.rule_id, "detail": r.detail}
                    for r in policy_result.blocking_rules
                ],
                "decision_record_id": record.record_id,
            }

        # Allowed: execute against the simulated environment.
        outcome = self._execute(request)
        record = build_record(
            request, input_state, policy_result, outcome, self.log.next_sequence
        )
        self.log.append(record)
        return {
            "decision": "allowed",
            "outcome": outcome,
            "decision_record_id": record.record_id,
        }

    def _execute(self, request: ActionRequest) -> str:
        if request.action_type is ActionType.DEPLOYMENT:
            return self.env.apply_deployment(request.service_id, request.target_version)
        if request.action_type is ActionType.CONFIG_CHANGE:
            return self.env.apply_config_change(
                request.service_id, request.config_key, request.config_value
            )
        if request.action_type is ActionType.ROLLBACK:
            return self.env.apply_rollback(request.service_id, request.target_version)
        raise GatewayError(f"Unsupported action type: {request.action_type}")


def _record_to_dict(record: DecisionRecord) -> dict:
    return {
        "record_id": record.record_id,
        "timestamp": record.timestamp,
        "actor": record.actor,
        "action": record.action,
        "input_state": record.input_state,
        "request_payload": record.request_payload,
        "decision": record.decision,
        "rule_results": record.rule_results,
        "outcome": record.outcome,
        "content_hash": record.content_hash,
        "integrity_verified": record.verify(),
    }