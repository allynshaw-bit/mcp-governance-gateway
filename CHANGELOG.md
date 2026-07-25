# Changelog

## [Unreleased]

## [0.1.0] - 2026-07-19

### Added
- MCP server exposing governed write actions over stdio
- Deterministic policy engine with six named rules (GOV001-GOV006)
- Immutable, hash-sealed decision records for every action attempt
- Append-only decision log with optional JSONL persistence and tamper detection
- Simulated environment seeded with generic regulated-institution services
- Ten MCP tools: reads, dry-run evaluation, three governed write paths, and audit-trail access
- 45 tests, all in-memory with no network
