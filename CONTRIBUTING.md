# Contributing

## Setup

```bash
uv sync --all-extras
uv run pytest
uv run ruff check src tests
```

## The determinism rule

The policy engine must stay deterministic. A rule that depends on a language
model, wall-clock time, or network state does not belong in it. Given the same
request and service state, the decision must always be identical.

## Adding a policy rule

1. Write the rule as a pure predicate in `src/gateway/policy.py`, returning a
   `RuleResult`. Assign the next `GOV` id.
2. Add it to `DEFAULT_RULES` in the intended evaluation position.
3. Write two tests: one where the rule blocks, one where it passes. A rule with
   only one of those is not enforcing anything.

## The safety rule

Write actions execute against the simulated environment only. A contribution
that wires the server to real infrastructure will not be accepted; that is a
different tool with a different risk profile. See ADR 0003.
