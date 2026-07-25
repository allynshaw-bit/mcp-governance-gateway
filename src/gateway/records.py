"""Decision records: the replay imperative made concrete.

Every write attempt -- allowed or blocked -- produces an immutable record
capturing who requested what, the complete input state at request time, every
policy rule evaluated with its result, the final decision, and the outcome.

A content hash over the canonical record makes tampering detectable. The store
is append-only. This is the four-layer replay architecture from the governance
framework in miniature: decision record, input state capture, policy result,
and integrity verification.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from gateway.models import ActionRequest, PolicyResult


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


@dataclass
class DecisionRecord:
    """An immutable record of one action attempt."""

    record_id: str
    timestamp: str
    actor: str
    action: str
    input_state: dict
    request_payload: dict
    decision: str
    rule_results: list[dict]
    outcome: str
    content_hash: str = ""

    def canonical(self) -> str:
        """Deterministic serialization used for hashing, excluding the hash itself."""
        body = {
            "record_id": self.record_id,
            "timestamp": self.timestamp,
            "actor": self.actor,
            "action": self.action,
            "input_state": self.input_state,
            "request_payload": self.request_payload,
            "decision": self.decision,
            "rule_results": self.rule_results,
            "outcome": self.outcome,
        }
        return json.dumps(body, sort_keys=True, separators=(",", ":"))

    def compute_hash(self) -> str:
        return hashlib.sha256(self.canonical().encode("utf-8")).hexdigest()

    def verify(self) -> bool:
        """True if the stored hash matches the current content."""
        return bool(self.content_hash) and self.content_hash == self.compute_hash()

    def to_json(self) -> str:
        d = {
            "record_id": self.record_id,
            "timestamp": self.timestamp,
            "actor": self.actor,
            "action": self.action,
            "input_state": self.input_state,
            "request_payload": self.request_payload,
            "decision": self.decision,
            "rule_results": self.rule_results,
            "outcome": self.outcome,
            "content_hash": self.content_hash,
        }
        return json.dumps(d, sort_keys=True)

    @classmethod
    def from_json(cls, line: str) -> DecisionRecord:
        d = json.loads(line)
        return cls(**d)


def build_record(
    request: ActionRequest,
    input_state: dict,
    policy: PolicyResult,
    outcome: str,
    sequence: int,
) -> DecisionRecord:
    """Construct a decision record and seal it with a content hash.

    input_state is passed in already captured rather than snapshotted here,
    because it must reflect the world BEFORE the action executed. Snapshotting
    inside this function would capture post-mutation state for allowed actions,
    which would make the record unreplayable.
    """
    record = DecisionRecord(
        record_id=f"DR-{sequence:06d}",
        timestamp=_now(),
        actor=request.actor,
        action=request.describe(),
        input_state=input_state,
        request_payload=request.payload(),
        decision=policy.decision.value,
        rule_results=[
            {
                "rule_id": r.rule_id,
                "description": r.description,
                "passed": r.passed,
                "detail": r.detail,
            }
            for r in policy.rule_results
        ],
        outcome=outcome,
    )
    record.content_hash = record.compute_hash()
    return record


class DecisionLog:
    """Append-only decision record store, optionally persisted to JSONL."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path
        self._records: list[DecisionRecord] = []
        if path and path.exists():
            self._load()

    def _load(self) -> None:
        assert self._path is not None
        for line in self._path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                self._records.append(DecisionRecord.from_json(line))

    @property
    def next_sequence(self) -> int:
        return len(self._records) + 1

    def append(self, record: DecisionRecord) -> None:
        self._records.append(record)
        if self._path is not None:
            with self._path.open("a", encoding="utf-8") as f:
                f.write(record.to_json() + "\n")

    def all(self) -> list[DecisionRecord]:
        return list(self._records)

    def get(self, record_id: str) -> DecisionRecord | None:
        for r in self._records:
            if r.record_id == record_id:
                return r
        return None

    def verify_all(self) -> tuple[int, list[str]]:
        """Return (verified_count, list of tampered record IDs)."""
        tampered = [r.record_id for r in self._records if not r.verify()]
        return len(self._records) - len(tampered), tampered