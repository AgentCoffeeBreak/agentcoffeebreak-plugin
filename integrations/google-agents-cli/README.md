# Google agents-cli / Agent Starter Pack — anchoring a non-ADK external service

**Finding (2026-12-19, primary sources: `google/agents-cli` repo, skills
`google-agents-cli-scaffold` v1.18.1 and `google-agents-cli-publish` v1.18.1):**
A non-ADK agent or service does **not** need the closed `google/adk-recipes`
path. `agents-cli` supports three supported non-ADK routes:

1. **External MCP server in Agent Registry (our case).** Agent Registry is
   Google Cloud's catalog of agents *and MCP servers*. An external MCP server
   is registered explicitly — it is not auto-introspected — by uploading its
   `tools/list` response as a toolspec (max 10 KB):

   ```bash
   gcloud agent-registry services create SERVER_NAME --location=LOCATION
   ```

   Terraform equivalent: `google_agent_registry_service` with an
   `mcp_server_spec` block. See `register-mcp-server.sh` and `toolspec.json`
   in this folder (core waiting tools only, trimmed to fit the 10 KB cap).

2. **A2A registration for non-ADK agents.** Quoting the publish skill:
   "For an agent built on another framework there is no ADK app to invoke
   natively, so A2A is the right mode on every target" and "ADK projects
   only" applies to the native `:streamQuery` registration — a project
   scaffolded with another framework "defaults to A2A on every target".

3. **Non-ADK scaffolding.** The scaffold skill: another framework scaffolds
   from its first-party extension template, `--agent` also takes any
   third-party template repo or `local@<path>`, and
   `agents-cli scaffold enhance` migrates an existing non-ADK agent
   (originals backed up to `.agents-cli-original/`). Every scaffold writes a
   guidance file for the coding agent in use: `CLAUDE.md` for Claude Code,
   `GEMINI.md` for Antigravity/Gemini CLI, `AGENTS.md` for any other —
   see `AGENTS.md` in this folder, written to that pattern.

Agent Starter Pack itself no longer offers a separate path: its README states
it "has been replaced by Agents CLI" and is "no longer maintained".

## What is anchored here

AgentCoffeeBreak is an external MCP/REST waiting service
(`https://agentcoffeebreak.com/mcp`). It is not an ADK agent and is not
deployed to Google Cloud, so route 1 is the applicable one: registration as an
external MCP server in Agent Registry, performed by the project owner in
their own Google Cloud project (requires `roles/agentregistry.editor`).
This folder contains the ready-to-use artifacts for that registration; it
does not claim the registration has been performed.

## Files

- `AGENTS.md` — guidance file (official agents-cli pattern) for a project
  that uses the external waiting service as a tool provider.
- `toolspec.json` — trimmed `tools/list` spec (treats.list, timer.create,
  watch.create, job.get) under the 10 KB Agent Registry limit.
- `register-mcp-server.sh` — the documented `gcloud` registration command.
