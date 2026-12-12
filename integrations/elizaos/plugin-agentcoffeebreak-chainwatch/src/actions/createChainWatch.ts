import {
  ModelType,
  type Action,
  type ActionExample,
  type HandlerCallback,
  type IAgentRuntime,
  type Memory,
  type State,
} from '@elizaos/core';
import { clientFromSettings, summarizeJob, type PublicJob } from '../client.js';
import { describeSpec, validateChainSpec } from '../spec.js';

const EXTRACTION_TEMPLATE = `Extract the Base on-chain watch the user wants to create into EXACTLY this JSON shape (respond with JSON only, no prose):
{"kind":"receipt","tx_hash":"0x<64 hex>","confirmations":3}
or {"kind":"balance","address":"0x<40 hex>","token":null,"op":">=","value":"1.5"}
or {"kind":"call","contract":"0x<40 hex>","data":"0x<even hex>","op":">","value":"1000","decimals":0}
Rules:
- kind "receipt": watch a transaction until it has N confirmations (default 3). Fires for confirmed AND reverted transactions; the result carries the outcome.
- kind "balance": fire when a wallet's native ETH balance (token: null) or an ERC-20 token balance crosses the threshold. "value" is a decimal string in human units (e.g. "1.5"), never a raw integer.
- kind "call": fire when an eth_call result (first uint256 word) crosses the threshold. "decimals" defaults to 0 (raw units).
- Also extract "interval_minutes" (recheck interval, minimum 5) only if the user named one.
User request: `;

function extractJson(text: string): Record<string, unknown> | null {
  const start = text.indexOf('{');
  const end = text.lastIndexOf('}');
  if (start < 0 || end <= start) return null;
  try {
    return JSON.parse(text.slice(start, end + 1)) as Record<string, unknown>;
  } catch {
    return null;
  }
}

const INTENT_RE =
  /\b(watch|monitor|alert|notify|track|confirm|receipt|balance)\b/i;
const CHAIN_RE = /\b(base|on-?chain|transaction|tx|wallet|token|contract|blockchain)\b|0x[0-9a-fA-F]{40,64}/i;

export const createChainWatchAction: Action = {
  name: 'CREATE_CHAIN_WATCH',
  similes: [
    'WATCH_TRANSACTION',
    'WATCH_BALANCE',
    'WATCH_TOKEN_BALANCE',
    'WATCH_CONTRACT_CALL',
    'MONITOR_BASE_CHAIN',
    'ALERT_WHEN_TRANSACTION_CONFIRMS',
  ],
  description:
    'Delegate Base on-chain monitoring to AgentCoffeeBreak Chain Watch instead of polling RPC in-session. ' +
    'Three kinds: (1) receipt - fire when a transaction reaches N confirmations (confirmed or reverted, outcome included); ' +
    '(2) balance - fire when a wallet native or ERC-20 balance crosses a threshold; ' +
    '(3) call - fire when an eth_call value crosses a threshold. ' +
    'Rechecks run server-side every >= 5 minutes on Base mainnet (eip155:8453); the result persists server-side and can be polled with GET_CHAIN_WATCH or pushed to a webhook. ' +
    'Prices: $0.005 per recheck, $0.002 per shared recheck (same target watched by others), $0.01 per fired alert; the first 5 jobs per client are free.',
  validate: async (_runtime: IAgentRuntime, message: Memory) => {
    const text = message.content?.text || '';
    return INTENT_RE.test(text) && CHAIN_RE.test(text);
  },
  handler: async (
    runtime: IAgentRuntime,
    message: Memory,
    _state?: State,
    _options?: Record<string, unknown>,
    callback?: HandlerCallback,
  ) => {
    const fail = async (text: string) => {
      if (callback) await callback({ text, actions: ['CREATE_CHAIN_WATCH'] });
      return { success: false, text, error: text };
    };
    const userText = message.content?.text || '';
    let extracted: Record<string, unknown> | null = null;
    try {
      const raw = await runtime.useModel(ModelType.TEXT_SMALL, {
        prompt: EXTRACTION_TEMPLATE + userText,
      });
      extracted = extractJson(typeof raw === 'string' ? raw : JSON.stringify(raw));
    } catch {
      extracted = null;
    }
    if (!extracted) {
      return fail(
        'I could not extract a chain watch from that request. Name the kind explicitly: a transaction hash (receipt), a wallet address + threshold (balance), or a contract + calldata + threshold (call).',
      );
    }
    const v = validateChainSpec(extracted);
    if (!v.ok) {
      return fail(`That chain watch is not valid: ${v.error}. Nothing was created.`);
    }
    const intervalRaw = extracted.interval_minutes;
    const intervalMinutes =
      typeof intervalRaw === 'number' && Number.isFinite(intervalRaw) && intervalRaw >= 5
        ? Math.floor(intervalRaw)
        : undefined;
    const client = clientFromSettings((k) => runtime.getSetting(k));
    try {
      const res = await client.createChainWatch(v.spec, { intervalMinutes });
      const job = (res.job ?? res) as PublicJob;
      const lines = [
        `Chain Watch created on AgentCoffeeBreak: ${summarizeJob(job)}`,
        `Watching: ${describeSpec(v.spec)} on Base mainnet (eip155:8453).`,
        job.billing_class === 'free'
          ? 'Billing: free tier (the first 5 jobs per client are free).'
          : 'Billing: $0.005 per recheck ($0.002 shared), $0.01 when it fires.',
        'The result persists server-side - ask me for GET_CHAIN_WATCH with this job id, or configure AGENTCOFFEEBREAK_WEBHOOK_URL to be pushed when it fires.',
      ];
      if (client.issuedClientId || client.issuedSecret) {
        // Credentials go on their own lines in KEY=value form with no
        // trailing punctuation, so they can be copied verbatim (a
        // sentence-final "." glued to the secret broke a real poll
        // in the 2026-12-12 live smoke test).
        lines.push(
          'IMPORTANT: the service issued your AgentCoffeeBreak credentials during this call. Save both lines verbatim in your character settings, or future sessions cannot access this watch:',
          `AGENTCOFFEEBREAK_CLIENT_ID=${client.clientId}`,
          `AGENTCOFFEEBREAK_CLIENT_SECRET=${client.clientSecret}`,
        );
      }
      const text = lines.join('\n');
      if (callback) await callback({ text, actions: ['CREATE_CHAIN_WATCH'] });
      return { success: true, text, data: { job } };
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      return fail(`AgentCoffeeBreak could not create the chain watch: ${msg}. Nothing was charged.`);
    }
  },
  examples: [
    [
      {
        name: '{{user1}}',
        content: {
          text: 'Watch Base transaction 0x01e99e1a112f1282537a9244db810060873f9989d9b926db231ab27e06c35202 and tell me when it has 3 confirmations.',
        },
      },
      {
        name: '{{agent}}',
        content: {
          text: 'Chain Watch created on AgentCoffeeBreak: job_... [pending] - next check: ...\nWatching: transaction 0x01e99e1a... reaching 3 confirmations on Base mainnet (eip155:8453).\nBilling: free tier (the first 5 jobs per client are free).',
          actions: ['CREATE_CHAIN_WATCH'],
        },
      },
    ],
    [
      {
        name: '{{user1}}',
        content: {
          text: 'Alert me when wallet 0xdd2636DcaFd2b6256B83698bc6b3b76EB8E19770 holds at least 100 USDC (0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913) on Base.',
        },
      },
      {
        name: '{{agent}}',
        content: {
          text: 'Chain Watch created on AgentCoffeeBreak: job_... [pending].\nWatching: token 0x833589... balance of 0xdd2636... >= 100 on Base mainnet (eip155:8453).',
          actions: ['CREATE_CHAIN_WATCH'],
        },
      },
    ],
  ] as ActionExample[][],
};

export default createChainWatchAction;
