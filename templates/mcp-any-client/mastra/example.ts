// Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com
/**
 * Mastra example: durable waiting tools for a Mastra agent.
 *
 * Mastra's own async covers waits inside one living run. This file
 * adds the case it cannot cover — the agent is fully off — as three
 * tools that hold the wait on the AgentCoffeeBreak service instead:
 *
 *   agentcoffeebreak-create-timer            a durable timer
 *   agentcoffeebreak-create-hl-margin-watch  a Hyperliquid margin
 *                                            guard (alerts only —
 *                                            never trades, no keys)
 *   agentcoffeebreak-get-job                 the resume call
 *
 * Register them on your agent:
 *   new Agent({ name: "...", tools: { createTimerTool,
 *     createHlMarginWatchTool, getJobTool }, ... })
 * Let the agent create a job, END THE RUN, and call get-job at the
 * start of the next run — the result is waiting there.
 *
 * Needs (in your Mastra project): @mastra/core and zod.
 * The framework-free core between the markers below is plain JS and
 * is what smoke_test.mjs exercises offline — no Mastra install, no
 * network, no live jobs.
 *
 * Identity: a stable self-chosen client id (ACB_CLIENT_ID, or
 * template-mcp-any-client-mastra-<random>). No signup, no API key:
 * the server issues a per-client secret in the first response; the
 * core captures it for the process. Persist it next to your client
 * id if the agent must resume across restarts.
 */
import { createTool } from "@mastra/core/tools";
import { z } from "zod";

// === framework-free core (plain JS — the smoke test runs this block) ===
const ACB_BASE_URL = "https://agentcoffeebreak.com";

function buildTimerBody(inSeconds, message) {
  return { in_seconds: inSeconds, message: message };
}

function buildMarginWatchBody(address) {
  // Hyperliquid margin-ratio guard: alert when the wallet's margin
  // ratio drops below 0.2. `value` is a decimal string — floats are
  // rejected by the service, never rounded.
  return {
    chain: {
      source: "hyperliquid",
      kind: "margin",
      address: address,
      op: "<",
      value: "0.2",
    },
    interval_minutes: 15,
  };
}

function createAcbClient(options) {
  const fetchImpl = options.fetchImpl || globalThis.fetch;
  let clientSecret = options.clientSecret || null;

  async function request(method, path, body) {
    const headers = {
      "user-agent": "template-mcp-any-client-mastra/1.0",
      accept: "application/json",
      "x-client-id": options.clientId,
    };
    if (clientSecret) headers["x-client-secret"] = clientSecret;
    const init = { method: method, headers: headers };
    if (body !== undefined) {
      headers["content-type"] = "application/json";
      init.body = JSON.stringify(body);
    }
    const res = await fetchImpl(ACB_BASE_URL + path, init);
    const payload = await res.json();
    if (payload && payload.client_secret && !clientSecret) {
      clientSecret = payload.client_secret;
    }
    if (!res.ok) {
      throw new Error(
        "AgentCoffeeBreak HTTP " + res.status + ": " +
          ((payload && payload.error) || res.statusText),
      );
    }
    return payload;
  }

  return {
    createTimer: function (inSeconds, message) {
      return request("POST", "/v1/timers",
                     buildTimerBody(inSeconds, message));
    },
    createWatch: function (body) {
      return request("POST", "/v1/watches", body);
    },
    getJob: function (jobId) {
      return request("GET", "/v1/jobs/" + jobId);
    },
    getClientSecret: function () {
      return clientSecret;
    },
  };
}
// === end framework-free core ===

const clientId =
  process.env.ACB_CLIENT_ID ??
  "template-mcp-any-client-mastra-" +
    Math.random().toString(16).slice(2, 8);

const acb = createAcbClient({ clientId: clientId });

// Mastra renamed the execute argument across versions (context ->
// inputData); read whichever the installed version passes.
function inputOf(args: any): any {
  return args?.context ?? args?.inputData ?? args ?? {};
}

export const createTimerTool = createTool({
  id: "agentcoffeebreak-create-timer",
  description:
    "Create a durable wake-up timer held by the AgentCoffeeBreak " +
    "service (first 5 jobs per client free, then $0.005). The agent " +
    "session may end right after this call; collect the fired " +
    "result in a later run with agentcoffeebreak-get-job.",
  inputSchema: z.object({
    inSeconds: z.number().int().positive()
      .describe("Seconds from now until the timer fires"),
    message: z.string().optional()
      .describe("Note delivered with the fired result"),
  }),
  execute: async (args: any) => {
    const input = inputOf(args);
    const res: any = await acb.createTimer(
      input.inSeconds, input.message ?? "Wake me.");
    return { jobId: res.job.id, response: res };
  },
});

export const createHlMarginWatchTool = createTool({
  id: "agentcoffeebreak-create-hl-margin-watch",
  description:
    "Create a Hyperliquid margin guard for a wallet address " +
    "(public address, never a private key): fires when the " +
    "wallet's margin ratio drops below 0.2, checked every 15 " +
    "minutes. Alerts only — it never trades. Rechecks $0.005 " +
    "($0.002 when the target is shared); a fired alert is $0.01. " +
    "First 5 jobs per client are free.",
  inputSchema: z.object({
    address: z.string()
      .describe("The wallet address to guard, 0x..."),
  }),
  execute: async (args: any) => {
    const input = inputOf(args);
    const res: any = await acb.createWatch(
      buildMarginWatchBody(input.address));
    return { jobId: res.job.id, response: res };
  },
});

export const getJobTool = createTool({
  id: "agentcoffeebreak-get-job",
  description:
    "Resume call: get one job's current state and, once fired, " +
    "its result and signed receipt. Call at the start of a new run " +
    "for every job id a previous run created. Free to call.",
  inputSchema: z.object({
    jobId: z.string().describe("A job id from a create call"),
  }),
  execute: async (args: any) => {
    const input = inputOf(args);
    const res: any = await acb.getJob(input.jobId);
    return { status: res.job.status, response: res };
  },
});
