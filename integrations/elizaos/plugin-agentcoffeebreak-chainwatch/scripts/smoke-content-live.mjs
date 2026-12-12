// Live smoke for the v0.2.0 content extension (Task Delegate +
// Shared Fetch), free tier only, through the plugin code paths.
//
// Usage:
//   node scripts/smoke-content-live.mjs probe
//     Creates ONE throwaway delegate on client eliza-preset-probe-
//     20261212 with the CANDIDATE preset sources and next_run_at ~now,
//     waits for the first delivered report and prints a per-source
//     readability verdict (status / error / excerpt). The delegate is
//     cancelled afterwards. This is the evidence base for which
//     sources the Trend Digest preset may ship.
//   node scripts/smoke-content-live.mjs smoke
//     Full action-path smoke on client eliza-content-smoke-20261212:
//     CREATE_DELEGATE handler (preset sources) -> a second delegate
//     via the client with next_run_at ~now to prove delivery ->
//     GET_DELEGATE handler shows the report -> FETCH_PAGE handler
//     reads one source end-to-end. Test delegates are cancelled at
//     the end. Uses 3 of the client's 5 free jobs.
import plugin, { AgentCoffeeBreakClient } from '../dist/index.js';

const MODE = process.argv[2] || 'smoke';

const CANDIDATES = [
  'https://news.ycombinator.com/',
  'https://simonwillison.net/atom/everything/',
  'https://www.theverge.com/rss/index.xml',
  'https://hnrss.org/frontpage',
  'https://www.platformer.news/feed',
  'https://feeds.arstechnica.com/arstechnica/technology-lab',
];

// Final preset sources - set from the probe verdict of 2026-12-12
// (see hidden_files/content-plugin-build-2026-12-12.md): all four
// returned HTTP 200 with real content through the service fetcher.
// news.ycombinator.com itself answered 419 ("Sorry") and was
// replaced - hnrss.org carries the same front page as RSS.
const PRESET_SOURCES = [
  'https://hnrss.org/frontpage',
  'https://simonwillison.net/atom/everything/',
  'https://www.theverge.com/rss/index.xml',
  'https://www.platformer.news/feed',
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function waitForReport(client, jobId, minutes = 12) {
  const deadline = Date.now() + minutes * 60 * 1000;
  while (Date.now() < deadline) {
    const job = await client.getJob(jobId);
    if (job.result && typeof job.result === 'object' && job.result.run >= 1) return job;
    console.log(new Date().toISOString(), 'waiting for first run, status:', job.status);
    await sleep(20000);
  }
  return null;
}

async function cancel(client, jobId) {
  try {
    await client.request('POST', `/v1/jobs/${jobId}/cancel`, {});
    console.log('cancelled', jobId);
  } catch (e) {
    console.log('cancel failed (non-fatal):', jobId, e.message);
  }
}

if (MODE === 'probe') {
  const client = new AgentCoffeeBreakClient({
    clientId: 'eliza-preset-probe-20261212',
    clientSecret: process.env.SMOKE_CLIENT_SECRET || null,
  });
  const next = new Date(Date.now() + 75_000).toISOString();
  const res = await client.createDelegate(
    CANDIDATES.map((url) => ({ url })),
    { intervalMinutes: 1440, nextRunAt: next },
  );
  const job = res.job ?? res;
  console.log('probe delegate:', job.id, '| secret captured:', !!client.clientSecret);
  const done = await waitForReport(client, job.id);
  if (!done) {
    console.log('PROBE RESULT: NO REPORT within deadline');
    process.exit(1);
  }
  for (const s of done.result.sources) {
    console.log(
      JSON.stringify({
        url: s.url,
        status: s.status,
        error: s.error,
        shared: s.shared,
        excerpt: (s.value || '').replace(/\s+/g, ' ').slice(0, 120),
      }),
    );
  }
  await cancel(client, job.id);
  console.log('PROBE RESULT: DONE');
} else if (MODE === 'smoke') {
  const CLIENT_ID = 'eliza-content-smoke-20261212';
  const settings = { AGENTCOFFEEBREAK_CLIENT_ID: CLIENT_ID };
  if (process.env.SMOKE_CLIENT_SECRET) settings.AGENTCOFFEEBREAK_CLIENT_SECRET = process.env.SMOKE_CLIENT_SECRET;
  const runtime = { getSetting: (k) => settings[k] ?? null, useModel: async () => '' };
  const msg = (text) => ({ content: { text } });
  const create = plugin.actions.find((a) => a.name === 'CREATE_DELEGATE');
  const get = plugin.actions.find((a) => a.name === 'GET_DELEGATE');
  const fetchPage = plugin.actions.find((a) => a.name === 'FETCH_PAGE');

  // 1) CREATE_DELEGATE through the action handler (preset sources).
  let createdText = '';
  const cres = await create.handler(
    runtime,
    msg(`Set up a daily trend digest from these sources: ${PRESET_SOURCES.join(' ')}`),
    undefined,
    undefined,
    async (c) => { createdText = c.text; return []; },
  );
  console.log('CREATE_DELEGATE success:', cres.success);
  console.log(createdText);
  if (!cres.success) process.exit(1);
  const jobA = createdText.match(/job_[A-Za-z0-9]+/)?.[0];
  const secret = createdText.match(/AGENTCOFFEEBREAK_CLIENT_SECRET=(\S+)/)?.[1] || process.env.SMOKE_CLIENT_SECRET || null;
  if (secret) settings.AGENTCOFFEEBREAK_CLIENT_SECRET = secret;
  console.log('delegate A:', jobA, '| secret available:', !!secret);

  // 2) Delivery proof: same sources, first run ~now, via the client.
  const client = new AgentCoffeeBreakClient({ clientId: CLIENT_ID, clientSecret: secret });
  const next = new Date(Date.now() + 75_000).toISOString();
  const res2 = await client.createDelegate(PRESET_SOURCES.map((url) => ({ url })), {
    intervalMinutes: 1440,
    nextRunAt: next,
  });
  const jobB = (res2.job ?? res2).id;
  console.log('delegate B (delivery proof):', jobB);
  const done = await waitForReport(client, jobB);
  console.log('delegate B report delivered:', !!done);
  if (done) {
    for (const s of done.result.sources) {
      console.log(' source:', s.url, '| status:', s.status, '| error:', s.error, '| excerpt:', (s.value || '').replace(/\s+/g, ' ').slice(0, 100));
    }
  }

  // 3) GET_DELEGATE through the action handler.
  let getText = '';
  const gres = await get.handler(runtime, msg(`Show me the latest report of delegate ${jobB}`), undefined, undefined, async (c) => { getText = c.text; return []; });
  console.log('GET_DELEGATE success:', gres.success);
  console.log(getText.split('\n').slice(0, 6).join('\n'));

  // 4) FETCH_PAGE through the action handler (waits for the sweep).
  let fetchText = '';
  const fres = await fetchPage.handler(
    runtime,
    msg(`Fetch and read this page: ${PRESET_SOURCES[0]}`),
    undefined,
    { maxWaitMs: 240_000 },
    async (c) => { fetchText = c.text; return []; },
  );
  console.log('FETCH_PAGE success:', fres.success);
  console.log(fetchText.split('\n')[0]);
  console.log('fetch text chars (incl. header):', fetchText.length);

  // 5) Tidy up the test delegates (the fetch job is one-shot, done).
  if (jobA) await cancel(client, jobA);
  await cancel(client, jobB);

  const ok = cres.success && !!done && gres.success && fres.success && fetchText.includes('[fired]');
  console.log('SMOKE RESULT:', ok ? 'PASSED' : 'FAILED - see lines above');
  process.exit(ok ? 0 : 1);
} else {
  console.error('unknown mode:', MODE, '(expected probe|smoke)');
  process.exit(2);
}
