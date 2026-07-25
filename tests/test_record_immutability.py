"""A decision record must capture the world before the action, not after.

This is the property that makes a record replayable. If an allowed deployment
recorded its own post-change version as the input state, the record would
describe a starting point that never existed.
"""

from __future__ import annotations

from gateway.core import GovernanceGateway
from tests.conftest import config, deploy


def test_allowed_deploy_records_pre_change_version() -> None:
    g = GovernanceGateway(log_path=None)
    # payments-api starts at 4.2.1 with a passing change record
    result = g.request_action(deploy("payments-api", version="5.0.0"))
    record = g.get_decision_record(result["decision_record_id"])

    # the service is now at 5.0.0
    assert g.get_service("payments-api")["current_version"] == "5.0.0"
    # but the record shows what the policy actually evaluated: 4.2.1
    assert record["input_state"]["current_version"] == "4.2.1"


def test_allowed_config_records_pre_change_value() -> None:
    g = GovernanceGateway(log_path=None)
    result = g.request_action(
        config("payments-api", key="timeout_ms", value="9000", change_window_open=True)
    )
    record = g.get_decision_record(result["decision_record_id"])

    assert g.get_service("payments-api")["config"]["timeout_ms"] == "9000"
    assert record["input_state"]["config"]["timeout_ms"] == "3000"


def test_input_state_still_verifies_after_mutation() -> None:
    """The record's hash covers the pre-change snapshot and stays valid."""
    g = GovernanceGateway(log_path=None)
    result = g.request_action(deploy("payments-api", version="5.0.0"))
    record = g.get_decision_record(result["decision_record_id"])
    assert record["integrity_verified"] is True