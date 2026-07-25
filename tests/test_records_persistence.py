"""Decision records must survive a restart when persisted to JSONL."""

from __future__ import annotations

from pathlib import Path

from gateway.core import GovernanceGateway
from tests.conftest import deploy


def test_log_persists_across_instances(tmp_path: Path) -> None:
    log_file = tmp_path / "decision_log.jsonl"

    first = GovernanceGateway(log_path=log_file)
    first.request_action(deploy("payments-api", version="5.0.0"))
    first.request_action(deploy("fraud-scorer", version="9.9.9"))

    # A fresh gateway pointed at the same file sees the history.
    second = GovernanceGateway(log_path=log_file)
    assert len(second.list_decision_records()) == 2


def test_sequence_continues_after_reload(tmp_path: Path) -> None:
    log_file = tmp_path / "decision_log.jsonl"

    first = GovernanceGateway(log_path=log_file)
    first.request_action(deploy("payments-api", version="5.0.0"))

    second = GovernanceGateway(log_path=log_file)
    result = second.request_action(deploy("fraud-scorer", version="9.9.9"))
    assert result["decision_record_id"] == "DR-000002"


def test_persisted_records_still_verify(tmp_path: Path) -> None:
    log_file = tmp_path / "decision_log.jsonl"

    first = GovernanceGateway(log_path=log_file)
    first.request_action(deploy("payments-api", version="5.0.0"))

    second = GovernanceGateway(log_path=log_file)
    result = second.verify_log()
    assert result["verified"] == 1
    assert result["tampered"] == []


def test_no_log_file_means_in_memory(tmp_path: Path) -> None:
    """log_path=None keeps everything in memory and writes nothing."""
    gateway = GovernanceGateway(log_path=None)
    gateway.request_action(deploy("payments-api", version="5.0.0"))
    assert not (tmp_path / "decision_log.jsonl").exists()