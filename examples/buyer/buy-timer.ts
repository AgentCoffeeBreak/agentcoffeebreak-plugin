// Buy one AgentCoffeeBreak timer for $0.01 — with the standard x402 client.
//
// No AgentCoffeeBreak SDK, no signup, no proprietary signature scheme:
// the payment is a plain x402 "exact" (EIP-3009) USDC transfer on Base,
// signed by the official @x402/fetch + @x402/evm libraries. Any standard
// x402 client can pay — nothing vendor-specific is involved.
//
// Honest notes:
// - AgentCoffeeBreak's first 5 jobs per client are FREE (no wallet at
//   all). This example deliberately takes the paid per-call path
//   (payment_mode: "per_call"), which skips the free tier.
// - The identical flow buys the other treats — just change the URL:
//   POST /v1/watches, POST /v1/fetches, POST /v1/delegates.
//
// Setup:
//   npm install @x402/fetch @x402/evm viem
//   EVM_PRIVATE_KEY=0x...   # a wallet holding a little USDC on Base
// Run: npx tsx buy-timer.ts

import { x402Client, wrapFetchWithPayment } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm/exact/client";
import { privateKeyToAccount } from "viem/accounts";

const signer = privateKeyToAccount(process.env.EVM_PRIVATE_KEY as `0x${string}`);

// Register the standard EVM "exact" scheme for all EVM networks.
const client = new x402Client().register("eip155:*", new ExactEvmScheme(signer));
const fetchWithPayment = wrapFetchWithPayment(fetch, client);

// The first call answers 402; the client reads the challenge, signs the
// USDC authorization and retries with the payment attached — automatically.
const res = await fetchWithPayment("https://agentcoffeebreak.com/v1/timers", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    in_seconds: 3600, // fire in one hour
    message: "Wake up — check the result",
    payment_mode: "per_call", // pay $0.01 for this one call via x402
  }),
});

const data = await res.json();
console.log("status:", res.status); // 201 once the payment settled
console.log("job id:", data.job_id); // poll GET /v1/jobs/<id> until it fires
// Save data.client_id + data.client_secret from this response: a first
// call without headers auto-provisions them (no signup) — they own the
// job, and job reads require them as x-client-id / x-client-secret.
