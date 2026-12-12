import {
  type Action,
  type ActionExample,
  type HandlerCallback,
  type IAgentRuntime,
  type Memory,
  type State,
} from '@elizaos/core';
import { clientFromSettings, summarizeDelegate, type PublicJob } from '../client.js';
import {
  delegatePriceLine,
  describeSources,
  extractUrls,
  parseIntervalMinutes,
  validateDelegateInterval,
  validateDelegateSources,
} from '../contentSpec.js';

const INTENT_RE = /\b(delegate|digest|report|briefing|roundup|summary|monitor these|watch these sources)\b/i;

export const createDelegateAction: Action = {
  name: 'CREATE_DELEGATE',
  similes: [
    'CREATE_REPORT',
    'SCHEDULE_DIGEST',
    'CREATE_TREND_DIGEST',
    'DELEGATE_RESEARCH',
    'SCHEDULE_SOURCE_REPORT',
  ],
  description:
    'Delegate a recurring web-source report to AgentCoffeeBreak Task Delegate instead of fetching and reading the sources in-session. ' +
    'Give 1-10 public source URLs (blogs, news sites, RSS feeds, landing pages) and an interval (5-1440 minutes, default daily). ' +
    'The service fetches every source server-side on schedule and delivers a deterministic digest report (daily-digest template, no LLM) as a pollable result or signed webhook. ' +
    'Prices: $0.02 per run for up to 5 sources, +$0.005 per extra source; the first 5 jobs per client are free. ' +
    'Note: platform content behind login/bot walls (Instagram, TikTok, YouTube watch pages) cannot be sources - public web pages and RSS feeds (including YouTube channel RSS) work.',
  validate: async (_runtime: IAgentRuntime, message: Memory) => {
    const text = message.content?.text || '';
    return INTENT_RE.test(text) && extractUrls(text).length > 0;
  },
  handler: async (
    runtime: IAgentRuntime,
    message: Memory,
    _state?: State,
    _options?: Record<string, unknown>,
    callback?: HandlerCallback,
  ) => {
    const fail = async (text: string) => {
      if (callback) await callback({ text, actions: ['CREATE_DELEGATE'] });
      return { success: false, text, error: text };
    };
    const userText = message.content?.text || '';
    // Sources are taken literally from the message - never invented.
    const urls = extractUrls(userText);
    if (!urls.length) {
      return fail(
        'I need the source URLs spelled out in the request (1-10 public http(s) URLs: blogs, news sites, RSS feeds). Nothing was created.',
      );
    }
    const v = validateDelegateSources(urls.map((url) => ({ url })));
    if (!v.ok) {
      return fail(`That delegate is not valid: ${v.error}. Nothing was created.`);
    }
    const iv = validateDelegateInterval(parseIntervalMinutes(userText) ?? undefined);
    if (!iv.ok) {
      return fail(`That delegate is not valid: ${iv.error}. Nothing was created.`);
    }
    const client = clientFromSettings((k) => runtime.getSetting(k));
    try {
      const res = await client.createDelegate(v.value, { intervalMinutes: iv.value });
      const job = (res.job ?? res) as PublicJob;
      const lines = [
        `Task Delegate created on AgentCoffeeBreak: ${summarizeDelegate(job)}`,
        `Sources (${v.value.length}): ${describeSources(v.value)}`,
        `Schedule: every ${iv.value} minutes. Each run fetches all sources server-side and stores a digest report - read it with GET_DELEGATE, or configure AGENTCOFFEEBREAK_WEBHOOK_URL to be pushed.`,
        job.billing_class === 'free'
          ? 'Billing: free tier (the first 5 jobs per client are free).'
          : `Billing: ${delegatePriceLine(v.value.length)}, charged per run.`,
      ];
      if (client.issuedClientId || client.issuedSecret) {
        // Credentials on their own KEY=value lines, no trailing
        // punctuation (see the 2026-12-12 smoke finding in
        // createChainWatch.ts).
        lines.push(
          'IMPORTANT: the service issued your AgentCoffeeBreak credentials during this call. Save both lines verbatim in your character settings, or future sessions cannot access this delegate:',
          `AGENTCOFFEEBREAK_CLIENT_ID=${client.clientId}`,
          `AGENTCOFFEEBREAK_CLIENT_SECRET=${client.clientSecret}`,
        );
      }
      const text = lines.join('\n');
      if (callback) await callback({ text, actions: ['CREATE_DELEGATE'] });
      return { success: true, text, data: { job } };
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      return fail(`AgentCoffeeBreak could not create the delegate: ${msg}. Nothing was charged.`);
    }
  },
  examples: [
    [
      {
        name: '{{user1}}',
        content: {
          text: 'Set up a daily trend digest for my content research from https://hnrss.org/frontpage and https://simonwillison.net/atom/everything/ - delegate it so I do not have to read them myself.',
        },
      },
      {
        name: '{{agent}}',
        content: {
          text: 'Task Delegate created on AgentCoffeeBreak: job_... [pending]\nSources (2): https://hnrss.org/frontpage, https://simonwillison.net/atom/everything/\nSchedule: every 1440 minutes. Each run fetches all sources server-side and stores a digest report - read it with GET_DELEGATE, or configure AGENTCOFFEEBREAK_WEBHOOK_URL to be pushed.\nBilling: free tier (the first 5 jobs per client are free).',
          actions: ['CREATE_DELEGATE'],
        },
      },
    ],
  ] as ActionExample[][],
};

export default createDelegateAction;
