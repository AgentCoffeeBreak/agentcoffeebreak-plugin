import {
  type Action,
  type ActionExample,
  type HandlerCallback,
  type IAgentRuntime,
  type Memory,
  type State,
} from '@elizaos/core';
import {
  clientFromSettings,
  summarizeFetch,
  type FetchResult,
  type PublicJob,
} from '../client.js';
import { extractUrls, validateFetchInput } from '../contentSpec.js';

const INTENT_RE = /\b(fetch|read|scrape|extract|download|get the (page|article|content|text)|read me)\b/i;
const DEFAULT_MAX_WAIT_MS = 150_000;
const POLL_MS = 5_000;
const MAX_TEXT_CHARS = 12_000;

export const fetchPageAction: Action = {
  name: 'FETCH_PAGE',
  similes: ['READ_PAGE', 'FETCH_URL', 'SHARED_FETCH', 'EXTRACT_PAGE_TEXT', 'READ_ARTICLE'],
  description:
    'Read one public web page as extracted clean text via AgentCoffeeBreak Shared Fetch instead of pulling raw HTML into context. ' +
    'The page is fetched once server-side and shared across customers (repeat reads are cheaper); the result carries the clean text, a content hash and a changed flag. ' +
    'Prices: $0.005 per fresh fetch, $0.002 when served from the shared cache; the first 5 jobs per client are free. ' +
    'Works for public pages, blogs, articles and RSS feeds; pages behind login/bot walls (Instagram, TikTok, YouTube watch pages) cannot be fetched.',
  validate: async (_runtime: IAgentRuntime, message: Memory) => {
    const text = message.content?.text || '';
    return INTENT_RE.test(text) && extractUrls(text).length > 0;
  },
  handler: async (
    runtime: IAgentRuntime,
    message: Memory,
    _state?: State,
    options?: Record<string, unknown>,
    callback?: HandlerCallback,
  ) => {
    const fail = async (text: string) => {
      if (callback) await callback({ text, actions: ['FETCH_PAGE'] });
      return { success: false, text, error: text };
    };
    const userText = message.content?.text || '';
    const urls = extractUrls(userText);
    if (!urls.length) {
      return fail('I need the page URL spelled out in the request (a public http(s) URL). Nothing was fetched.');
    }
    const v = validateFetchInput({ url: urls[0] });
    if (!v.ok) {
      return fail(`That fetch is not valid: ${v.error}. Nothing was fetched.`);
    }
    const maxWaitMs =
      typeof options?.maxWaitMs === 'number' && options.maxWaitMs >= 0
        ? options.maxWaitMs
        : DEFAULT_MAX_WAIT_MS;
    const client = clientFromSettings((k) => runtime.getSetting(k));
    try {
      const res = await client.createFetch(v.value.url, {
        selector: v.value.selector,
        freshnessSeconds: v.value.freshnessSeconds,
        knownHash: v.value.knownHash,
      });
      let job = (res.job ?? res) as PublicJob;
      // The fetch completes on the next service sweep (~60 s). Poll
      // briefly so the caller gets the text in the same turn; if it
      // takes longer, hand back the job id - the result persists.
      let waited = 0;
      while (job.status === 'pending' && waited < maxWaitMs) {
        job = await client.getJob(job.id);
        if (job.status !== 'pending') break;
        await new Promise((r) => setTimeout(r, POLL_MS));
        waited += POLL_MS;
      }
      const header = `Shared Fetch ${summarizeFetch(job)}`;
      const lines = [header];
      if (client.issuedClientId || client.issuedSecret) {
        lines.push(
          'IMPORTANT: the service issued your AgentCoffeeBreak credentials during this call. Save both lines verbatim in your character settings:',
          `AGENTCOFFEEBREAK_CLIENT_ID=${client.clientId}`,
          `AGENTCOFFEEBREAK_CLIENT_SECRET=${client.clientSecret}`,
        );
      }
      if (job.status !== 'fired') {
        lines.push(
          'The fetch is still running server-side. Its result persists - the extracted text will be readable under this job id via the AgentCoffeeBreak API (GET /v1/jobs/<id>).',
        );
        const text = lines.join('\n');
        if (callback) await callback({ text, actions: ['FETCH_PAGE'] });
        return { success: true, text, data: { job } };
      }
      const r = (job.result ?? {}) as FetchResult;
      if (r.unchanged || r.text === null) {
        lines.push('The page is unchanged since the copy you already hold (known_hash matched) - no text returned.');
      } else if (typeof r.text === 'string') {
        const truncated = r.text.length > MAX_TEXT_CHARS;
        lines.push(truncated ? r.text.slice(0, MAX_TEXT_CHARS) : r.text);
        if (truncated) {
          lines.push(`[text truncated at ${MAX_TEXT_CHARS} chars - full text is stored in job ${job.id}]`);
        }
      } else {
        lines.push('The fetch completed without text (the page may be empty or blocked).');
      }
      lines.push(
        job.billing_class === 'free'
          ? 'Billing: free tier (the first 5 jobs per client are free).'
          : 'Billing: $0.005 fresh fetch / $0.002 from the shared cache.',
      );
      const text = lines.join('\n');
      if (callback) await callback({ text, actions: ['FETCH_PAGE'] });
      return { success: true, text, data: { job } };
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      return fail(`AgentCoffeeBreak could not fetch the page: ${msg}. Nothing was charged.`);
    }
  },
  examples: [
    [
      {
        name: '{{user1}}',
        content: { text: 'Fetch and read this article for me: https://simonwillison.net/2026/Dec/12/example/' },
      },
      {
        name: '{{agent}}',
        content: {
          text: 'Shared Fetch job_... [fired] - changed: true - shared cache: false - text: 4210 chars - hash: 9f2ab41c77e0…\n<extracted article text>\nBilling: free tier (the first 5 jobs per client are free).',
          actions: ['FETCH_PAGE'],
        },
      },
    ],
  ] as ActionExample[][],
};

export default fetchPageAction;
