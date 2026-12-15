#!/usr/bin/env node
// Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com
/**
 * Offline smoke test for the Mastra example — Node built-ins only.
 *
 * Extracts the framework-free core block from example.ts and runs
 * the full create -> secret capture -> resume cycle against a fake
 * fetch: no Mastra install, no network, no live jobs. Also checks
 * the Mastra glue surface (tool ids, imports, attribution).
 *
 *     node smoke_test.mjs
 */
import { readFileSync } from "node:fs";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const HERE = dirname(fileURLToPath(import.meta.url));
const src = readFileSync(HERE + "/example.ts", "utf8");

let failures = 0;
let checks = 0;
function check(name, fn) {
  checks += 1;
  try {
    const out = fn();
    if (out && typeof out.then === "function") {
      return out.then(
        () => console.log("ok   " + name),
        (exc) => {
          failures += 1;
          console.log("FAIL " + name + ": " + exc.message);
        },
      );
    }
    console.log("ok   " + name);
  } catch (exc) {
    failures += 1;
    console.log("FAIL " + name + ": " + exc.message);
  }
  return null;
}
function assert(cond, msg) {
  if (!cond) throw new Error(msg || "assertion failed");
}
function deepEqual(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}

const ADDRESS = "0x" + "ef".repeat(20);
const pending = [];

// ---------------------------------------------------------- glue surface
pending.push(check("glue: createTool + zod + tool ids + attribution", () => {
  for (const needle of [
    'from "@mastra/core/tools"',
    'from "zod"',
    "createTool(",
    "agentcoffeebreak-create-timer",
    "agentcoffeebreak-create-hl-margin-watch",
    "agentcoffeebreak-get-job",
    "template-mcp-any-client-mastra-",
  ]) {
    assert(src.includes(needle), "example.ts missing: " + needle);
  }
}));

// ---------------------------------------------------------- core block
const START = "// === framework-free core";
const END = "// === end framework-free core ===";
const core = src.slice(src.indexOf(START), src.indexOf(END));
assert(core.length > 500, "core block not found");

const sandbox = {};
vm.runInNewContext(
  core + "\n;globalThis.__acb = { buildTimerBody, buildMarginWatchBody," +
    " createAcbClient, ACB_BASE_URL };",
  sandbox,
);
const { buildTimerBody, buildMarginWatchBody, createAcbClient } =
  sandbox.__acb;

pending.push(check("payload builders are exact", () => {
  assert(deepEqual(buildTimerBody(3600, "wake me"),
                   { in_seconds: 3600, message: "wake me" }));
  assert(deepEqual(buildMarginWatchBody(ADDRESS), {
    chain: { source: "hyperliquid", kind: "margin", address: ADDRESS,
             op: "<", value: "0.2" },
    interval_minutes: 15,
  }));
  assert(typeof buildMarginWatchBody(ADDRESS).chain.value === "string",
         "threshold must be a string, never a float");
}));

// ---------------------------------------------------------- fake fetch
const calls = [];
async function fakeFetch(url, init) {
  calls.push({ url, init });
  const path = url.replace("https://agentcoffeebreak.com", "");
  let payload;
  if (path === "/v1/timers") {
    payload = { job: { id: "job_fake_timer" },
                client_secret: "sec_fake_789" };
  } else if (path === "/v1/watches") {
    payload = { job: { id: "job_fake_watch" } };
  } else if (path.startsWith("/v1/jobs/")) {
    payload = { job: { id: path.split("/").pop(), status: "fired",
                       result: { value: "0.18" } } };
  } else {
    throw new Error("unexpected path " + path);
  }
  return { ok: true, status: 200, statusText: "OK",
           json: async () => payload };
}

pending.push(check("create -> secret capture -> resume via fake fetch",
  async () => {
    const client = createAcbClient({
      clientId: "template-mcp-any-client-mastra-smoke",
      fetchImpl: fakeFetch,
    });
    const timer = await client.createTimer(3600, "wake me");
    assert(timer.job.id === "job_fake_timer");
    assert(calls[0].init.method === "POST");
    assert(calls[0].init.headers["x-client-id"] ===
           "template-mcp-any-client-mastra-smoke");
    assert(!("x-client-secret" in calls[0].init.headers),
           "first call must not carry a secret");
    assert(deepEqual(JSON.parse(calls[0].init.body),
                     { in_seconds: 3600, message: "wake me" }));
    assert(client.getClientSecret() === "sec_fake_789");

    const watch = await client.createWatch(buildMarginWatchBody(ADDRESS));
    assert(watch.job.id === "job_fake_watch");
    assert(calls[1].init.headers["x-client-secret"] === "sec_fake_789",
           "issued secret must ride from the second call on");
    assert(deepEqual(JSON.parse(calls[1].init.body),
                     buildMarginWatchBody(ADDRESS)));

    const job = await client.getJob("job_fake_watch");
    assert(job.job.status === "fired");
    assert(calls[2].url.endsWith("/v1/jobs/job_fake_watch"));
    assert(calls[2].init.method === "GET");
  }));

pending.push(check("HTTP errors surface as thrown errors", async () => {
  const failing = createAcbClient({
    clientId: "template-mcp-any-client-mastra-smoke",
    fetchImpl: async () => ({ ok: false, status: 402, statusText: "Payment Required",
      json: async () => ({ error: "payment required" }) }),
  });
  let threw = false;
  try {
    await failing.createTimer(60, "x");
  } catch (exc) {
    threw = /402/.test(exc.message) && /payment required/.test(exc.message);
  }
  assert(threw, "expected a thrown 402 error");
}));

await Promise.all(pending);
console.log(`\n${checks - failures}/${checks} checks passed`);
if (failures) process.exit(1);
