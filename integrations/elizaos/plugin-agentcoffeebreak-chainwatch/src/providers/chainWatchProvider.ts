import type { IAgentRuntime, Memory, Provider, State } from '@elizaos/core';
import { clientFromSettings, isChainWatch, summarizeJob } from '../client.js';

/**
 * Injects this client's AgentCoffeeBreak Chain Watch state into the
 * agent's context: pending watches (with next check time) and the
 * most recent fired results. Read-only and silent when no client is
 * configured - a provider must never break or pollute the prompt for
 * characters that do not use the service.
 */
export const chainWatchProvider: Provider = {
  name: 'agentcoffeebreakChainWatches',
  description:
    "This client's AgentCoffeeBreak Chain Watch jobs on Base: pending watches and fired results (receipt outcomes, balance/call observations).",
  get: async (runtime: IAgentRuntime, _message: Memory, _state: State) => {
    const client = clientFromSettings((k) => runtime.getSetting(k));
    if (!client.clientId || !client.clientSecret) return { text: '' };
    try {
      const jobs = (await client.listJobs(20)).filter(isChainWatch);
      if (!jobs.length) return { text: '' };
      const pending = jobs.filter((j) => j.status === 'pending' || j.status === 'paused');
      const fired = jobs.filter((j) => j.status === 'fired').slice(0, 5);
      const lines: string[] = ['# AgentCoffeeBreak Chain Watches (Base, eip155:8453)'];
      if (pending.length) {
        lines.push('Pending:');
        for (const j of pending) lines.push(`- ${summarizeJob(j)}`);
      }
      if (fired.length) {
        lines.push('Recently fired:');
        for (const j of fired) lines.push(`- ${summarizeJob(j)}`);
      }
      return {
        text: lines.join('\n'),
        values: {
          agentcoffeebreakChainWatchPending: pending.length,
          agentcoffeebreakChainWatchFired: fired.length,
        },
        data: { jobs },
      };
    } catch {
      // Context injection is best-effort; a network hiccup must not
      // break the agent's turn.
      return { text: '' };
    }
  },
};

export default chainWatchProvider;
