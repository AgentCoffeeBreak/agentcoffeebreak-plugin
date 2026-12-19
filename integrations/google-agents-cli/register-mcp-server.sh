#!/usr/bin/env bash
# Register an external MCP server in Google Cloud Agent Registry (Preview).
# Source: google/agents-cli skill google-agents-cli-publish (Agent Registry
# section) — external MCP servers are not auto-introspected; upload the
# tools/list response as a toolspec (max 10 KB, no us/eu multi-region).
# Requires: gcloud with roles/agentregistry.editor on the target project.
set -euo pipefail
: "${GOOGLE_CLOUD_PROJECT:?set GOOGLE_CLOUD_PROJECT}"
: "${LOCATION:=us-central1}"
: "${SERVER_NAME:=agentcoffeebreak-waiting}"

# toolspec.json in this folder is the trimmed tools/list response.
gcloud agent-registry services create "$SERVER_NAME" \
  --project="$GOOGLE_CLOUD_PROJECT" \
  --location="$LOCATION" \
  --mcp-server-spec-file="$(dirname "$0")/toolspec.json"
