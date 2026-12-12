// Component tests for @agentcoffeebreak/plugin-chainwatch.
// Run against the compiled dist/ with a mocked ElizaOS runtime and a
// stubbed global fetch - no network, no real runtime needed.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import plugin, {
  AgentCoffeeBreakClient,
  AgentCoffeeBreakError,
  validateChainSpec,
  validateDelegateSources,
  validateDelegateInterval,
  validateFetchInput,
  extractUrls,
  parseIntervalMinutes,
} from '../dist/index.js';

const TX = '0x01e99e1a112f1282537a9244db810060873f9989d9b926db231ab27e06c35202';
const ADDR = '0xdd2636DcaFd2b6256B83698bc6b3b76EB8E19770';
const USDC = '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913';

function mockRuntime({ settings = {}, modelReply = '' } = {}) {
  return {
    getSetting: (k) => settings[k] ?? null,
    useModel: async () => modelReply,
  };
}
const msg = (text) => ({ content: { text } });
function captureCallback() {
  const calls = [];
  return { calls, cb: async (c) => { calls.push(c); return []; } };
}
function stubFetch(handler) {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url, init });
    const { status, body } = handler(url, init);
    return {
      ok: status >= 200 && status < 300,
      status,
      statusText: '',
      text: async () => (typeof body === 'string' ? body : JSON.stringify(body)),
    };
  };
  return calls;
}

// ---------- plugin shape ----------
test('plugin shape: name, 5 actions, 1 provider, examples present', () => {
  assert.equal(plugin.name, 'plugin-agentcoffeebreak-chainwatch');
  assert.ok(plugin.description.length > 50);
  assert.deepEqual(plugin.actions.map((a) => a.name), [
    'CREATE_CHAIN_WATCH',
    'GET_CHAIN_WATCH',
    'CREATE_DELEGATE',
    'GET_DELEGATE',
    'FETCH_PAGE',
  ]);
  assert.equal(plugin.providers.length, 1);
  assert.equal(plugin.providers[0].name, 'agentcoffeebreakChainWatches');
  for (const a of plugin.actions) {
    assert.ok(a.examples?.length >= 1, `${a.name} has examples`);
    assert.equal(typeof a.validate, 'function');
    assert.equal(typeof a.handler, 'function');
  }
});

// ---------- spec validation (mirrors the service validator) ----------
test('validateChainSpec: receipt ok + lowercased, default confirmations', () => {
  const v = validateChainSpec({ kind: 'receipt', tx_hash: TX.toUpperCase().replace('0X', '0x') });
  assert.equal(v.ok, true);
  assert.equal(v.spec.tx_hash, TX);
  assert.equal(v.spec.confirmations, 3);
});
test('validateChainSpec: bad tx hash rejected', () => {
  assert.equal(validateChainSpec({ kind: 'receipt', tx_hash: '0x1234' }).ok, false);
});
test('validateChainSpec: balance ok (native + token), bad op rejected', () => {
  assert.equal(validateChainSpec({ kind: 'balance', address: ADDR, op: '>=', value: '1.5' }).ok, true);
  const t = validateChainSpec({ kind: 'balance', address: ADDR, token: USDC, op: '<', value: '100' });
  assert.equal(t.ok, true);
  assert.equal(t.spec.token, USDC.toLowerCase());
  assert.equal(validateChainSpec({ kind: 'balance', address: ADDR, op: '!=', value: '1' }).ok, false);
  assert.equal(validateChainSpec({ kind: 'balance', address: ADDR, op: '>', value: 5 }).ok, false);
});
test('validateChainSpec: call ok, bad calldata rejected', () => {
  assert.equal(
    validateChainSpec({ kind: 'call', contract: ADDR, data: '0x70a08231', op: '>', value: '0' }).ok,
    true,
  );
  assert.equal(
    validateChainSpec({ kind: 'call', contract: ADDR, data: '0x123', op: '>', value: '0' }).ok,
    false,
  );
});
test('validateChainSpec: confirmations bounds', () => {
  assert.equal(validateChainSpec({ kind: 'receipt', tx_hash: TX, confirmations: 0 }).ok, true);
  assert.equal(validateChainSpec({ kind: 'receipt', tx_hash: TX, confirmations: 1001 }).ok, false);
  assert.equal(validateChainSpec({ kind: 'receipt', tx_hash: TX, confirmations: 2.5 }).ok, false);
});

// ---------- client ----------
test('client: createChainWatch posts chain spec with identity headers', async () => {
  const calls = stubFetch(() => ({
    status: 201,
    body: { job: { id: 'job_x1', type: 'watch', treat_id: 'chain-watch', status: 'pending' } },
  }));
  const c = new AgentCoffeeBreakClient({ clientId: 'tester', clientSecret: 's3cret' });
  const res = await c.createChainWatch({ kind: 'receipt', tx_hash: TX, confirmations: 3 });
  assert.equal(res.job.id, 'job_x1');
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, 'https://agentcoffeebreak.com/v1/watches');
  assert.equal(calls[0].init.headers['x-client-id'], 'tester');
  assert.equal(calls[0].init.headers['x-client-secret'], 's3cret');
  assert.match(calls[0].init.headers['user-agent'], /elizaos-plugin-agentcoffeebreak-chainwatch/);
  const body = JSON.parse(calls[0].init.body);
  assert.deepEqual(body.chain, { kind: 'receipt', tx_hash: TX, confirmations: 3 });
});
test('client: captures an issued secret from a response (first use)', async () => {
  stubFetch(() => ({ status: 201, body: { job: { id: 'job_x2' }, client_secret: 'issued-123' } }));
  const c = new AgentCoffeeBreakClient({ clientId: 'fresh-client' });
  await c.createChainWatch({ kind: 'receipt', tx_hash: TX, confirmations: 3 });
  assert.equal(c.clientSecret, 'issued-123');
  assert.equal(c.issuedSecret, 'issued-123');
});
test('client: error response still captures secret, throws with status', async () => {
  stubFetch(() => ({ status: 402, body: { error: 'free tier exhausted', client_secret: 'issued-err' } }));
  const c = new AgentCoffeeBreakClient({ clientId: 'fresh-client' });
  await assert.rejects(
    () => c.createChainWatch({ kind: 'receipt', tx_hash: TX, confirmations: 3 }),
    (e) => e instanceof AgentCoffeeBreakError && e.status === 402,
  );
  assert.equal(c.clientSecret, 'issued-err');
});

// ---------- CREATE_CHAIN_WATCH action ----------
const create = plugin.actions[0];
test('create action validate: intent gating', async () => {
  const rt = mockRuntime();
  assert.equal(await create.validate(rt, msg(`Watch Base transaction ${TX} until it confirms`)), true);
  assert.equal(await create.validate(rt, msg('Write a poem about the sea')), false);
});
test('create action handler: receipt watch end-to-end (mocked model + API)', async () => {
  const calls = stubFetch(() => ({
    status: 201,
    body: {
      job: { id: 'job_abc', type: 'watch', treat_id: 'chain-watch', status: 'pending', billing_class: 'free', next_check_at: '2026-12-12T20:10:00Z' },
      client_secret: 'issued-xyz',
    },
  }));
  const rt = mockRuntime({
    settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test' },
    modelReply: JSON.stringify({ kind: 'receipt', tx_hash: TX, confirmations: 3 }),
  });
  const { calls: cbCalls, cb } = captureCallback();
  const res = await create.handler(rt, msg(`Watch ${TX} for 3 confirmations`), undefined, undefined, cb);
  assert.equal(res.success, true);
  assert.equal(calls.length, 1);
  const body = JSON.parse(calls[0].init.body);
  assert.equal(body.chain.kind, 'receipt');
  assert.match(cbCalls[0].text, /job_abc/);
  assert.match(cbCalls[0].text, /free tier/);
  // the freshly issued secret must be surfaced so the operator saves it
  assert.match(cbCalls[0].text, /issued-xyz/);
});
test('create action handler: invalid extracted spec -> no API call, honest failure', async () => {
  const calls = stubFetch(() => ({ status: 201, body: {} }));
  const rt = mockRuntime({ modelReply: JSON.stringify({ kind: 'receipt', tx_hash: '0xnope' }) });
  const { cb } = captureCallback();
  const res = await create.handler(rt, msg('watch this tx'), undefined, undefined, cb);
  assert.equal(res.success, false);
  assert.equal(calls.length, 0);
});

// ---------- GET_CHAIN_WATCH action ----------
const get = plugin.actions[1];
test('get action handler: by job id', async () => {
  const calls = stubFetch(() => ({
    status: 200,
    body: { job: { id: 'job_abc', type: 'watch', treat_id: 'chain-watch', status: 'fired', result: { outcome: 'confirmed', block_number: 123, confirmations: 5, network: 'eip155:8453' } } },
  }));
  const rt = mockRuntime({ settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test', AGENTCOFFEEBREAK_CLIENT_SECRET: 's' } });
  const { calls: cbCalls, cb } = captureCallback();
  const res = await get.handler(rt, msg('status of job_abc please'), undefined, undefined, cb);
  assert.equal(res.success, true);
  assert.match(calls[0].url, /\/v1\/jobs\/job_abc$/);
  assert.match(cbCalls[0].text, /confirmed/);
});
test('get action handler: no identity -> honest failure, no API call', async () => {
  const calls = stubFetch(() => ({ status: 200, body: {} }));
  const rt = mockRuntime();
  const { cb } = captureCallback();
  const res = await get.handler(rt, msg('status of job_abc'), undefined, undefined, cb);
  assert.equal(res.success, false);
  assert.equal(calls.length, 0);
});

// ---------- provider ----------
const provider = plugin.providers[0];
test('provider: injects only chain watches; silent without secret', async () => {
  stubFetch(() => ({
    status: 200,
    body: {
      jobs: [
        { id: 'job_w1', type: 'watch', treat_id: 'chain-watch', status: 'pending', next_check_at: '2026-12-12T20:10:00Z' },
        { id: 'job_t1', type: 'timer', treat_id: 'wake-up-call', status: 'pending' },
        { id: 'job_c1', type: 'watch', treat_id: 'condition-watch', status: 'pending' },
      ],
    },
  }));
  const rt = mockRuntime({ settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test', AGENTCOFFEEBREAK_CLIENT_SECRET: 's' } });
  const out = await provider.get(rt, msg('hi'), {});
  assert.match(out.text, /job_w1/);
  assert.doesNotMatch(out.text, /job_t1|job_c1/);
  const silent = await provider.get(mockRuntime(), msg('hi'), {});
  assert.equal(silent.text, '');
});

// ---------- content spec validation (delegate + fetch) ----------
test('extractUrls: finds literal URLs only, dedupes, strips trailing punctuation', () => {
  const urls = extractUrls('read https://a.example/feed, and https://b.example/x. plus https://a.example/feed again');
  assert.deepEqual(urls, ['https://a.example/feed', 'https://b.example/x']);
  assert.deepEqual(extractUrls('no links here'), []);
});
test('validateDelegateSources: ok + dedupe; >10 and bad URL rejected', () => {
  const ok = validateDelegateSources([{ url: 'https://a.example/' }, { url: 'https://a.example/' }, 'https://b.example/rss']);
  assert.equal(ok.ok, true);
  assert.equal(ok.value.length, 2);
  const many = Array.from({ length: 11 }, (_, i) => ({ url: `https://s${i}.example/` }));
  assert.equal(validateDelegateSources(many).ok, false);
  assert.equal(validateDelegateSources([{ url: 'ftp://a.example/' }]).ok, false);
  assert.equal(validateDelegateSources([]).ok, false);
  assert.equal(validateDelegateSources([{ url: 'https://a.example/', selector: '.post' }]).ok, true);
});
test('validateDelegateInterval + parseIntervalMinutes', () => {
  assert.deepEqual(validateDelegateInterval(undefined), { ok: true, value: 1440 });
  assert.equal(validateDelegateInterval(4).ok, false);
  assert.equal(validateDelegateInterval(1441).ok, false);
  assert.equal(parseIntervalMinutes('every 6 hours'), 360);
  assert.equal(parseIntervalMinutes('every 30 minutes'), 30);
  assert.equal(parseIntervalMinutes('a daily digest'), 1440);
  assert.equal(parseIntervalMinutes('every morning'), 1440);
  assert.equal(parseIntervalMinutes('whenever'), null);
});
test('validateFetchInput: ok; bad freshness / hash rejected', () => {
  assert.equal(validateFetchInput({ url: 'https://a.example/page' }).ok, true);
  assert.equal(validateFetchInput({ url: 'https://a.example/', freshnessSeconds: 29 }).ok, false);
  assert.equal(validateFetchInput({ url: 'https://a.example/', freshnessSeconds: 300 }).ok, true);
  assert.equal(validateFetchInput({ url: 'https://a.example/', knownHash: 'xyz' }).ok, false);
  assert.equal(validateFetchInput({ url: 'https://a.example/', knownHash: 'a'.repeat(64) }).ok, true);
  assert.equal(validateFetchInput({ url: 'not a url' }).ok, false);
});

// ---------- client: delegate + fetch ----------
test('client: createDelegate posts sources + interval to /v1/delegates', async () => {
  const calls = stubFetch(() => ({
    status: 201,
    body: { job: { id: 'job_d1', type: 'delegate', treat_id: 'task-delegate', status: 'pending' }, client_secret: 'issued-del' },
  }));
  const c = new AgentCoffeeBreakClient({ clientId: 'tester' });
  const res = await c.createDelegate([{ url: 'https://a.example/' }], { intervalMinutes: 1440 });
  assert.equal(res.job.id, 'job_d1');
  assert.equal(calls[0].url, 'https://agentcoffeebreak.com/v1/delegates');
  const body = JSON.parse(calls[0].init.body);
  assert.deepEqual(body.sources, [{ url: 'https://a.example/' }]);
  assert.equal(body.interval_minutes, 1440);
  assert.equal(c.issuedSecret, 'issued-del');
});
test('client: createFetch posts url to /v1/fetches', async () => {
  const calls = stubFetch(() => ({
    status: 201,
    body: { job: { id: 'job_f1', type: 'fetch', treat_id: 'shared-fetch', status: 'pending' } },
  }));
  const c = new AgentCoffeeBreakClient({ clientId: 'tester', clientSecret: 's' });
  await c.createFetch('https://a.example/page', { freshnessSeconds: 600 });
  assert.equal(calls[0].url, 'https://agentcoffeebreak.com/v1/fetches');
  const body = JSON.parse(calls[0].init.body);
  assert.equal(body.url, 'https://a.example/page');
  assert.equal(body.freshness_seconds, 600);
});

// ---------- CREATE_DELEGATE action ----------
const createDelegate = plugin.actions[2];
test('create delegate validate: needs intent + a literal URL', async () => {
  const rt = mockRuntime();
  assert.equal(await createDelegate.validate(rt, msg('Set up a daily digest from https://a.example/feed')), true);
  assert.equal(await createDelegate.validate(rt, msg('Set up a daily digest from my favourite blogs')), false);
  assert.equal(await createDelegate.validate(rt, msg('Fetch https://a.example/page for me')), false);
});
test('create delegate handler: end-to-end (stub API), daily interval parsed', async () => {
  const calls = stubFetch(() => ({
    status: 201,
    body: { job: { id: 'job_d9', type: 'delegate', treat_id: 'task-delegate', status: 'pending', billing_class: 'free' }, client_secret: 'issued-d9' },
  }));
  const rt = mockRuntime({ settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test' } });
  const { calls: cbCalls, cb } = captureCallback();
  const res = await createDelegate.handler(
    rt,
    msg('Delegate a daily trend digest from https://a.example/feed and https://b.example/rss'),
    undefined, undefined, cb,
  );
  assert.equal(res.success, true);
  const body = JSON.parse(calls[0].init.body);
  assert.equal(body.sources.length, 2);
  assert.equal(body.interval_minutes, 1440);
  assert.match(cbCalls[0].text, /job_d9/);
  assert.match(cbCalls[0].text, /issued-d9/);
});
test('create delegate handler: >10 URLs -> honest failure, no API call', async () => {
  const calls = stubFetch(() => ({ status: 201, body: {} }));
  const rt = mockRuntime({ settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test' } });
  const { cb } = captureCallback();
  const many = Array.from({ length: 11 }, (_, i) => `https://s${i}.example/`).join(' ');
  const res = await createDelegate.handler(rt, msg(`delegate a digest from ${many}`), undefined, undefined, cb);
  assert.equal(res.success, false);
  assert.equal(calls.length, 0);
});

// ---------- GET_DELEGATE action ----------
const getDelegate = plugin.actions[3];
test('get delegate handler: latest report summarized per source', async () => {
  stubFetch(() => ({
    status: 200,
    body: {
      job: {
        id: 'job_d9', type: 'delegate', treat_id: 'task-delegate', status: 'pending',
        result: {
          run: 2, generated_at: '2026-12-12T07:00:00Z',
          sources: [
            { url: 'https://a.example/feed', status: 200, value: 'Top story today', error: null },
            { url: 'https://b.example/rss', status: null, value: null, error: 'fetch failed' },
          ],
        },
      },
    },
  }));
  const rt = mockRuntime({ settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test', AGENTCOFFEEBREAK_CLIENT_SECRET: 's' } });
  const { calls: cbCalls, cb } = captureCallback();
  const res = await getDelegate.handler(rt, msg('Show the latest report of delegate job_d9'), undefined, undefined, cb);
  assert.equal(res.success, true);
  assert.match(cbCalls[0].text, /sources ok: 1\/2/);
  assert.match(cbCalls[0].text, /Top story today/);
  assert.match(cbCalls[0].text, /ERROR: fetch failed/);
});
test('get delegate handler: non-delegate job -> honest failure', async () => {
  stubFetch(() => ({ status: 200, body: { job: { id: 'job_w1', type: 'watch', treat_id: 'chain-watch', status: 'pending' } } }));
  const rt = mockRuntime({ settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test', AGENTCOFFEEBREAK_CLIENT_SECRET: 's' } });
  const { cb } = captureCallback();
  const res = await getDelegate.handler(rt, msg('report of job_w1'), undefined, undefined, cb);
  assert.equal(res.success, false);
});

// ---------- FETCH_PAGE action ----------
const fetchPage = plugin.actions[4];
test('fetch page handler: creates, polls, returns extracted text', async () => {
  const calls = stubFetch((url) => {
    if (url.endsWith('/v1/fetches')) {
      return { status: 201, body: { job: { id: 'job_f9', type: 'fetch', treat_id: 'shared-fetch', status: 'pending', billing_class: 'free' } } };
    }
    return {
      status: 200,
      body: { job: { id: 'job_f9', type: 'fetch', treat_id: 'shared-fetch', status: 'fired', billing_class: 'free', result: { text: 'Clean article text.', hash: 'a'.repeat(64), changed: true, shared: false } } },
    };
  });
  const rt = mockRuntime({ settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test', AGENTCOFFEEBREAK_CLIENT_SECRET: 's' } });
  const { calls: cbCalls, cb } = captureCallback();
  const res = await fetchPage.handler(rt, msg('Fetch and read https://a.example/article please'), undefined, { maxWaitMs: 1000 }, cb);
  assert.equal(res.success, true);
  assert.equal(calls[0].url, 'https://agentcoffeebreak.com/v1/fetches');
  assert.match(cbCalls[0].text, /Clean article text\./);
  assert.match(cbCalls[0].text, /free tier/);
});
test('fetch page handler: still pending after wait -> job id handed back', async () => {
  stubFetch((url) => {
    if (url.endsWith('/v1/fetches')) {
      return { status: 201, body: { job: { id: 'job_f8', type: 'fetch', treat_id: 'shared-fetch', status: 'pending' } } };
    }
    return { status: 200, body: { job: { id: 'job_f8', type: 'fetch', treat_id: 'shared-fetch', status: 'pending' } } };
  });
  const rt = mockRuntime({ settings: { AGENTCOFFEEBREAK_CLIENT_ID: 'eliza-test', AGENTCOFFEEBREAK_CLIENT_SECRET: 's' } });
  const { calls: cbCalls, cb } = captureCallback();
  const res = await fetchPage.handler(rt, msg('read https://a.example/slow'), undefined, { maxWaitMs: 0 }, cb);
  assert.equal(res.success, true);
  assert.match(cbCalls[0].text, /still running/);
});
