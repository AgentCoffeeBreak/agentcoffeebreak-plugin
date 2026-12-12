import type { Plugin } from '@elizaos/core';
import { createChainWatchAction } from './actions/createChainWatch.js';
import { getChainWatchAction } from './actions/getChainWatch.js';
import { createDelegateAction } from './actions/createDelegate.js';
import { getDelegateAction } from './actions/getDelegate.js';
import { fetchPageAction } from './actions/fetchPage.js';
import { chainWatchProvider } from './providers/chainWatchProvider.js';
import { DEFAULT_BASE_URL } from './client.js';

export { AgentCoffeeBreakClient, AgentCoffeeBreakError, clientFromSettings } from './client.js';
export type { ChainSpec, DelegateSource, PublicJob } from './client.js';
export { validateChainSpec, describeSpec } from './spec.js';
export {
  validateDelegateSources,
  validateDelegateInterval,
  validateFetchInput,
  extractUrls,
  parseIntervalMinutes,
} from './contentSpec.js';
export { createChainWatchAction } from './actions/createChainWatch.js';
export { getChainWatchAction } from './actions/getChainWatch.js';
export { createDelegateAction } from './actions/createDelegate.js';
export { getDelegateAction } from './actions/getDelegate.js';
export { fetchPageAction } from './actions/fetchPage.js';
export { chainWatchProvider } from './providers/chainWatchProvider.js';

/**
 * AgentCoffeeBreak for ElizaOS - one plugin, three hosted services
 * (https://agentcoffeebreak.com), so a character delegates waiting,
 * watching and reading instead of burning its own session:
 * - Chain Watch: Base on-chain monitoring (receipt / balance / call),
 *   rechecks server-side every >= 5 minutes.
 * - Task Delegate: recurring digest reports over 1-10 public web
 *   sources (blogs, news, RSS) on a 5-1440 minute schedule - the
 *   trend-digest loop for content agents (see examples/trend-digest).
 * - Shared Fetch: read one public page as extracted clean text,
 *   shared across customers, with hash + changed flag.
 * Results persist server-side and are polled via the GET_* actions,
 * injected by the provider, or pushed to a webhook. The first 5 jobs
 * per client are free; prices per service are in the action texts.
 */
export const agentCoffeeBreakChainWatchPlugin: Plugin = {
  name: 'plugin-agentcoffeebreak-chainwatch',
  description:
    'AgentCoffeeBreak for ElizaOS: delegate Base on-chain monitoring (Chain Watch), recurring web-source digest reports (Task Delegate, e.g. a daily trend digest for content agents) and clean-text page reads (Shared Fetch) to a hosted service. First 5 jobs free; delegate $0.02/run (up to 5 sources), fetch $0.005 fresh / $0.002 shared, chain recheck $0.005.',
  config: {
    AGENTCOFFEEBREAK_BASE_URL: DEFAULT_BASE_URL,
  },
  init: async (_config, runtime) => {
    const hasId = !!runtime.getSetting('AGENTCOFFEEBREAK_CLIENT_ID');
    const hasSecret = !!runtime.getSetting('AGENTCOFFEEBREAK_CLIENT_SECRET');
    if (hasId && hasSecret) {
      console.log('[agentcoffeebreak] ready (configured client)');
    } else {
      console.log(
        '[agentcoffeebreak] ready (no client configured - the first create/fetch auto-provisions one and returns its credentials once)',
      );
    }
  },
  actions: [
    createChainWatchAction,
    getChainWatchAction,
    createDelegateAction,
    getDelegateAction,
    fetchPageAction,
  ],
  providers: [chainWatchProvider],
};

export default agentCoffeeBreakChainWatchPlugin;
