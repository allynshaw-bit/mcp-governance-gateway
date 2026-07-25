# Security Policy

## Reporting a vulnerability

Open a [security advisory](https://github.com/brianpelow/mcp-governance-gateway/security/advisories/new) rather than a public issue.

## Scope

This server acts only against an in-memory simulated environment. It does not
connect to real infrastructure, make outbound network calls, or execute content
from its inputs. The one side effect is appending to a local decision log file
when a log path is configured.

## A note on the threat model

The decision record's content hash detects tampering with a record after it is
written. It does not prevent an attacker with write access to the log file from
deleting records or truncating the file. Append-only integrity at the storage
layer -- write-once storage, external anchoring of hashes -- is out of scope for
a demonstration server and would be part of any real deployment.
