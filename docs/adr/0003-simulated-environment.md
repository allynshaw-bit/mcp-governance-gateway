# 0003. The server acts on a simulated environment, never real infrastructure

**Status:** Accepted

## Context

The point of this server is to demonstrate governed agentic action: an agent
requesting a write, policy gating it, the action executing, a record being
produced. Demonstrating that convincingly means the write has to actually do
something.

The obvious way to make it real is to wire it to real infrastructure. That is
also how a demonstration becomes a liability. An MCP server that can deploy to
real systems is a loaded weapon pointed at whatever it is connected to, and it
cannot be safely handed to someone to try.

## Decision

The server acts against a simulated environment it fully owns: an in-memory
system-of-record seeded with a handful of generic services. Write actions
mutate that model and nothing else.

The README states this plainly, twice, so no one mistakes it for a live
deployment tool.

## Consequences

**Accepted:** The server does not prove it can drive real infrastructure. It
proves the governance flow around such a drive -- policy gating, execution,
recording, integrity -- which is the part worth demonstrating and the part that
is hard to get right.

**Gained:** Anyone can run it without risk. The whole flow is deterministic and
testable, because the target is deterministic. Adapting it to a real target is
a matter of replacing one module -- the environment -- while the policy engine
and the decision record, the parts that carry the governance value, stay
exactly as they are.
