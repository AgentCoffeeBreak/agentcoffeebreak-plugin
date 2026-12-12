// Real-runtime load test: construct an actual ElizaOS AgentRuntime
// (@elizaos/core 1.7.2 + @elizaos/plugin-sql PGLite adapter), register
// the built plugin, initialize, and assert our actions + provider are
// registered. No model provider is configured, so no LLM is called;
// this proves the plugin loads in a genuine runtime, not only mocks.
import { AgentRuntime } from '@elizaos/core';
import sqlPlugin from '@elizaos/plugin-sql';
import chainWatchPlugin from '../dist/index.js';

const character = {
  name: 'ChainWatchSmoke',
  bio: ['Load-test character for the AgentCoffeeBreak Chain Watch plugin.'],
  system: 'You are a load-test character.',
  messageExamples: [],
  topics: [],
  adjectives: [],
  style: { all: [], chat: [], post: [] },
  plugins: [],
  settings: { PGLITE_DATA_DIR: '/tmp/eliza-loadtest/db' },
};

const runtime = new AgentRuntime({
  character,
  plugins: [sqlPlugin, chainWatchPlugin],
});

try {
  await runtime.initialize();
  const actionNames = runtime.actions.map((a) => a.name);
  const providerNames = runtime.providers.map((p) => p.name);
  console.log('registered actions:', actionNames.join(', '));
  console.log('registered providers:', providerNames.join(', '));
  const missing = [];
  if (!actionNames.includes('CREATE_CHAIN_WATCH')) missing.push('CREATE_CHAIN_WATCH');
  if (!actionNames.includes('GET_CHAIN_WATCH')) missing.push('GET_CHAIN_WATCH');
  if (!providerNames.includes('agentcoffeebreakChainWatches')) missing.push('provider');
  if (missing.length) {
    console.error('LOAD TEST FAILED - missing:', missing.join(', '));
    process.exitCode = 1;
  } else {
    console.log('LOAD TEST PASSED: plugin registered in a real AgentRuntime');
  }
} finally {
  await runtime.stop().catch(() => {});
}
