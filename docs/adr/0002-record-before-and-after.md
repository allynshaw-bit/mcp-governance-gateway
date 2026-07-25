# 0002. Record blocked actions too, and capture input state before execution

**Status:** Accepted

## Context

Two questions came up while building the decision record.

First: should a blocked action produce a record? It changed nothing, so there
is an argument that there is nothing to record.

Second: an allowed action mutates the service. When exactly is the input state
captured? The first implementation executed the action and then built the
record, which snapshotted the service after the mutation. A deployment to
version 5.0.0 recorded its own input state as already being 5.0.0.

## Decision

Blocked actions are recorded. The record of a refusal is often more valuable
than the record of a success -- it is the evidence that a control fired, which
is exactly what an examiner asks for.

Input state is captured before execution. The record must reflect the world the
policy evaluated, not the world the action produced. A record whose input state
already includes the change it authorized describes a starting point that never
existed, and cannot be replayed.

## Consequences

The audit trail contains every attempt, not only the ones that took effect. A
run that is mostly refusals still produces a complete record of what was tried
and why each attempt was stopped.

A regression test asserts the pre-execution capture directly: after an allowed
deployment, the service shows the new version while its decision record shows
the old one. This was a real bug caught by that test before the record design
was locked.
