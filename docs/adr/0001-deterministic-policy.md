# 0001. The policy engine is deterministic

**Status:** Accepted

## Context

An agent asks to deploy. Something has to decide whether that is allowed. A
language model could make that call flexibly, weighing context a rule set
cannot anticipate.

It would also make a different call on different runs, and it could authorize
an action for a reason that does not correspond to any stated rule. For a
control that gates real change, both are disqualifying. A governance decision
has to be explainable by pointing at the rule that produced it, and it has to
be the same decision every time the same facts are presented.

## Decision

The policy engine is purely rule-based. Each rule is a named predicate over
the action request and the service state. An action is allowed only if every
applicable rule passes. No language model participates in the decision.

Rules evaluate in a fixed order so decision records are reproducible.

## Consequences

**Accepted:** The engine only enforces what has been explicitly encoded. A
situation no rule anticipates is allowed by default. New risks require new
rules.

**Gained:** Every decision is explainable by citing the rule that produced it.
The same request against the same state always yields the same decision, which
is what lets the decision record function as evidence rather than as a log of
one model's mood.
