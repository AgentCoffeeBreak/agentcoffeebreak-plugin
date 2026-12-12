// Live smoke test through the PLUGIN code path (not a raw API call):
// 1. CREATE_CHAIN_WATCH action handler with a stub runtime (settings +
//    model extraction stub) creates a receipt watch on the live
//    AgentCoffeeBreak service, free tier, client eliza-smoke-20261212.
// 2. The client_secret issued on first use is parsed from the action
//    result text (exactly what a human operator would do).
// 3. GET_CHAIN_WATCH + the provider are exercised with those settings
//    while polling until the watch fires (the watched tx is an old,
//    deeply confirmed Base mainnet settlement, so the first recheck
//    fires it). Read-only afterwards; nothing else is created.
import plugin, { AgentCoffeeBreakClient } from '../dist/index.js';

const CLIENT_ID = 'eliza-smoke-20261212';
const TX = '0x01e99e1a112f1282537a9244db810060873f9989d9b926db231ab27e06c35202';
const create = plugin.actions.find((a) => a.name === 'CREATE_CHAIN_WATCH');
const get = plugin.actions.find((a) => a.name === 'GET_CHAIN_WATCH');
const provider = plugin.providers[0];

const settings = { AGENTCOFFEEBREAK_CLIENT_ID: CLIENT_ID };
const runtime = {
  getSetting: (k) => settings[k] ?? null,
  useModel: async () => JSON.stringify({ kind: 'receipt', tx_hash: TX, confirmations: 3 }),
};
const msg = (text) => ({ content: { text } });

let jobId = process.env.SMOKE_JOB_ID || null;
let secret = process.env.SMOKE_CLIENT_SECRET || null;
if (!jobId) {
  let createdText = '';
  const res = await create.handler(
    runtime,
    msg(`Watch Base transaction ${TX} and tell me when it has 3 confirmations`),
    undefined,
    undefined,
    async (c) => { createdText = c.text; return []; },
  );
  console.log('CREATE success:', res.success);
  console.log(createdText);
  if (!res.success) process.exit(1);
  jobId = createdText.match(/job_[A-Za-z0-9]+/)?.[0];
  secret = createdText.match(/AGENTCOFFEEBREAK_CLIENT_SECRET=(\S+)/)?.[1] || null;
}
console.log('job:', jobId, '| secret issued on first use:', !!secret);
if (!jobId) process.exit(1);
if (secret) settings.AGENTCOFFEEBREAK_CLIENT_SECRET = secret;

const client = new AgentCoffeeBreakClient({
  clientId: CLIENT_ID,
  clientSecret: settings.AGENTCOFFEEBREAK_CLIENT_SECRET || null,
});
const deadline = Date.now() + 10 * 60 * 1000;
let job = null;
while (Date.now() < deadline) {
  job = await client.getJob(jobId);
  console.log(new Date().toISOString(), 'status:', job.status);
  if (job.status === 'fired') break;
  await new Promise((r) => setTimeout(r, 20000));
}
console.log('final job:', JSON.stringify(job, null, 2));

// Exercise GET_CHAIN_WATCH + provider with the now-complete settings.
let getText = '';
const gres = await get.handler(runtime, msg(`status of ${jobId}`), undefined, undefined, async (c) => { getText = c.text; return []; });
console.log('GET_CHAIN_WATCH success:', gres.success, '-', getText);
const prov = await provider.get(runtime, msg('context'), {});
console.log('provider text:', prov.text.split('\n')[0] || '(empty)');
console.log('SMOKE RESULT:', job?.status === 'fired' ? 'PASSED (watch fired)' : `ENDED status=${job?.status}`);
