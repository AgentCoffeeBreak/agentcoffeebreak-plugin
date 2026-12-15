#!/usr/bin/env bash
# Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com
# The three moves of this template as raw curl: create, end session,
# resume. No signup, no API key — the FIRST response contains a
# per-client secret ("client_secret"); save it and send it as the
# x-client-secret header from then on (the examples in this pack do
# this automatically; here it is by hand, once).
set -euo pipefail

BASE="https://agentcoffeebreak.com"
CID="${ACB_CLIENT_ID:-template-mcp-any-client-rest-manual}"
SECRET="${ACB_CLIENT_SECRET:-}"   # from your first response; see below

auth=(-H "x-client-id: $CID")
[ -n "$SECRET" ] && auth+=(-H "x-client-secret: $SECRET")

# 1) Create a durable 1-hour timer ($0.005 — first 5 jobs are free).
#    The response carries {"job": {"id": "job_..."}, "client_secret": "..."}
#    on the first call. Put that secret in ACB_CLIENT_SECRET and re-run
#    with it set: it is your identity for every later call.
curl -s -X POST "$BASE/v1/timers" \
  "${auth[@]}" -H 'content-type: application/json' \
  -d '{"in_seconds": 3600, "message": "Any-client template demo timer - wake me in 1 hour."}'
echo

# 2) Create a Hyperliquid margin watch (alerts only — the service
#    reads the public info API; the address is public, never a key).
#    Fires when the wallet's margin ratio drops below 0.2.
if [ -n "${ACB_WATCH_ADDRESS:-}" ]; then
  curl -s -X POST "$BASE/v1/watches" \
    "${auth[@]}" -H 'content-type: application/json' \
    -d "{\"chain\": {\"source\": \"hyperliquid\", \"kind\": \"margin\", \"address\": \"$ACB_WATCH_ADDRESS\", \"op\": \"<\", \"value\": \"0.2\"}, \"interval_minutes\": 15}"
  echo
fi

# 3) END THE SESSION. Later — in any session, from any machine —
#    resume with the job id from step 1 or 2:
# JOB_ID="job_..."   # from the create response
# curl -s "$BASE/v1/jobs/$JOB_ID" -H "x-client-id: $CID" -H "x-client-secret: $SECRET"
#
# One-call session rebuild (active jobs + recent history + prices):
# curl -s "$BASE/v1/billing/balance" -H "x-client-id: $CID" -H "x-client-secret: $SECRET"
