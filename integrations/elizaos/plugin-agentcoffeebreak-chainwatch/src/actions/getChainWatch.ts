import {
  type Action,
  type ActionExample,
  type HandlerCallback,
  type IAgentRuntime,
  type Memory,
  type State,
} from '@elizaos/core';
import { clientFromSettings, isChainWatch, summarizeJob } from '../client.js';

const JOB_ID_RE = /job_[A-Za-z0-9]+/;

export const getChainWatchAction: Action = {
  name: 'GET_CHAIN_WATCH',
  similes: ['CHECK_CHAIN_WATCH', 'CHAIN_WATCH_STATUS', 'GET_WATCH_RESULT'],
  description:
    'Read the status and result of an AgentCoffeeBreak Chain Watch job (free to poll). ' +
    'With a job id in the message, returns that job: pending (with next check time) or fired with the observed on-chain result ' +
    '(outcome confirmed/reverted, observed value, block number, confirmations). Without a job id, lists this client\'s recent chain watches.',
  validate: async (_runtime: IAgentRuntime, message: Memory) => {
    const text = message.content?.text || '';
    return JOB_ID_RE.test(text) || /\b(status|result|fired|check)\b/i.test(text) && /\b(watch|job)\b/i.test(text);
  },
  handler: async (
    runtime: IAgentRuntime,
    message: Memory,
    _state?: State,
    _options?: Record<string, unknown>,
    callback?: HandlerCallback,
  ) => {
    const done = async (text: string, success = true, data?: Record<string, unknown>) => {
      if (callback) await callback({ text, actions: ['GET_CHAIN_WATCH'] });
      return { success, text, data, error: success ? undefined : text };
    };
    const client = clientFromSettings((k) => runtime.getSetting(k));
    if (!client.clientId) {
      return done(
        'No AgentCoffeeBreak client is configured or was provisioned in this session yet - create a chain watch first (CREATE_CHAIN_WATCH), or set AGENTCOFFEEBREAK_CLIENT_ID / AGENTCOFFEEBREAK_CLIENT_SECRET.',
        false,
      );
    }
    const text = message.content?.text || '';
    const m = text.match(JOB_ID_RE);
    try {
      if (m) {
        const job = await client.getJob(m[0]);
        return done(`Chain Watch ${summarizeJob(job)}`, true, { job });
      }
      const jobs = (await client.listJobs(20)).filter(isChainWatch);
      if (!jobs.length) return done('This client has no chain watches yet.');
      const lines = jobs.map((j) => `- ${summarizeJob(j)}`);
      return done(`Recent chain watches:\n${lines.join('\n')}`, true, { jobs });
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      return done(`Could not read chain watch state from AgentCoffeeBreak: ${msg}`, false);
    }
  },
  examples: [
    [
      {
        name: '{{user1}}',
        content: { text: 'What is the status of chain watch job_9cde9b078a67c0f7bee64397?' },
      },
      {
        name: '{{agent}}',
        content: {
          text: 'Chain Watch job_9cde9b078a67c0f7bee64397 [fired] - outcome: confirmed - block: 12345678 - confirmations: 3 - network: eip155:8453',
          actions: ['GET_CHAIN_WATCH'],
        },
      },
    ],
  ] as ActionExample[][],
};

export default getChainWatchAction;
