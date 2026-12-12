import type { Plugin } from '@elizaos/core';
import { createChainWatchAction } from './actions/createChainWatch.js';
import { getChainWatchAction } from './actions/getChainWatch.js';
import { chainWatchProvider } from './providers/chainWatchProvider.js';
import { DEFAULT_BASE_URL } from './client.js';

export { AgentCoffeeBreakClient, AgentCoffeeBreakError, clientFromSettings } from './client.js';
export type { ChainSpec, PublicJob } from './client.js';
export { validateChainSpec, describeSpec } from './spec.js';
export { createChainWatchAction } from './actions/createChainWatch.js';
export { getChainWatchAction } from './actions/getChainWatch.js';
export { chainWatchProvider } from './providers/chainWatchProvider.js';

/**
 * AgentCoffeeBreak Chain Watch - ElizaOS plugin.
 *
 * Lets an ElizaOS character delegate Base on-chain monitoring to the
 * hosted AgentCoffeeBreak service (https://agentcoffeebreak.com)
 * instead of burning its own session on RPC polling:
 * - receipt watch: a transaction reaching N confirmations
 * - balance watch: a wallet / ERC-20 balance crossing a threshold
 * - call watch: an eth_call value crossing a threshold
 * Rechecks run server-side; results persist and are polled via
 * GET_CHAIN_WATCH, injected by the provider, or pushed to a webhook.
 * Prices: $0.005 per recheck, $0.002 shared, $0.01 per fired alert;
 * the first 5 jobs per client are free.
 */
export const agentCoffeeBreakChainWatchPlugin: Plugin = {
  name: 'plugin-agentcoffeebreak-chainwatch',
  description:
    'AgentCoffeeBreak Chain Watch: delegate Base on-chain monitoring (transaction receipts, wallet/token balances, contract reads) to a hosted watcher. Recheck $0.005, shared $0.002, fired alert $0.01; first 5 jobs free.',
  config: {
    AGENTCOFFEEBREAK_BASE_URL: DEFAULT_BASE_URL,
  },
  init: async (_config, runtime) => {
    const hasId = !!runtime.getSetting('AGENTCOFFEEBREAK_CLIENT_ID');
    const hasSecret = !!runtime.getSetting('AGENTCOFFEEBREAK_CLIENT_SECRET');
    if (hasId && hasSecret) {
      console.log('[agentcoffeebreak-chainwatch] ready (configured client)');
    } else {
      console.log(
        '[agentcoffeebreak-chainwatch] ready (no client configured - the first CREATE_CHAIN_WATCH auto-provisions one and returns its credentials once)',
      );
    }
  },
  actions: [createChainWatchAction, getChainWatchAction],
  providers: [chainWatchProvider],
};

export default agentCoffeeBreakChainWatchPlugin;
