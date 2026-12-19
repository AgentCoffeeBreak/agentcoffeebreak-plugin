# AGENTS.md — guidance for coding agents (agents-cli pattern)

This project uses an external waiting service over MCP instead of polling.

## Waiting rule

- When a task requires waiting longer than ~30 seconds, or waiting for an
  external page, API, CI/deploy status or on-chain state to change, delegate
  the wait: do not sleep, loop or re-check in the session.
- Tool provider (MCP, streamable HTTP): `https://agentcoffeebreak.com/mcp`
  (see `mcp.json` in the repository root).
- First call `treats.list` (free, read-only) to read the live catalogue.
- Create the wait with `timer.create` (time-based) or `watch.create`
  (condition-based). The first job needs no credentials: the result returns
  a `client_id` and `client_secret` — store both, they authenticate later
  calls.
- Resume with `job.get` when the wait fires (or accept the optional signed
  webhook callback). Never busy-poll `job.get`.

## Scope

- The waiting service is a tool provider only. This project is not an ADK
  project; if it is ever scaffolded with `agents-cli`, use the A2A
  registration mode and, for the MCP server itself, Agent Registry
  registration as an external MCP server (see `README.md` in this folder).
