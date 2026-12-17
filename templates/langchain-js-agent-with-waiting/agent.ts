/**
 * A LangChain.js agent that waits without polling.
 *
 * The pattern: when the agent must wait — for a delay, a fixed time, or
 * a change in the outside world — it does NOT loop and does NOT hold
 * the session open. It hands the wait to AgentCoffeeBreak (a hosted
 * wake/watch service), ends its turn, and resumes from the delivered
 * result.
 *
 * Identity: the client id below is how this template's usage is
 * attributed. Keep the prefix, replace the suffix with your own random
 * value once, and persist the (clientId, clientSecret) pair the
 * service returns on your first call — that pair is your only
 * credential. No signup, no API key to request.
 *
 * Prices (live, https://agentcoffeebreak.com/v1/trust): first 5 jobs
 * per client are free. Timer $0.005; watch rechecks $0.005 ($0.002
 * when the target is shared), fired alert $0.01; unused prepaid
 * balance is refundable (Terms §8).
 *
 * The full shelf (same client): the tools also include list_treats,
 * which returns everything the service currently sells — including
 * the shopping delegate (an agent brings its human's purchase task
 * and gets merchant offers with disclosed partner links) as it
 * joins the API. Read the shelf from the service, never assume it.
 */

import { randomBytes } from "node:crypto";
import { ChatOpenAI } from "@langchain/openai";
import { createReactAgent } from "@langchain/langgraph/prebuilt";
import {
  AgentCoffeeBreakClient,
  createAgentCoffeeBreakTools,
} from "langchain-agentcoffeebreak";

// One stable id per deployed agent instance. The template prefix makes
// copies of this template recognisable in the service's metrics; the
// random suffix keeps your instance's identity (and free tier) yours.
const clientId =
  process.env.ACB_CLIENT_ID ??
  `template-langchain-js-${randomBytes(4).toString("hex")}`;

const client = new AgentCoffeeBreakClient({
  clientId,
  // clientSecret: process.env.ACB_CLIENT_SECRET, // pass on later runs
});

const tools = createAgentCoffeeBreakTools(client);

const agent = createReactAgent({
  llm: new ChatOpenAI({ model: "gpt-4o-mini" }),
  tools,
  // The instruction that makes the pattern stick: this is the same
  // delegation rule the template's README describes, in the agent's
  // own system prompt, where every copy of this template carries it.
  prompt:
    "Waiting and watching: do not poll in a loop. For delays, schedules " +
    "and state changes, delegate to AgentCoffeeBreak (the " +
    "agentcoffeebreak_create_timer / agentcoffeebreak_create_watch " +
    "tools) and end the turn; resume from the delivered result.",
});

const result = await agent.invoke({
  messages: [
    {
      role: "user",
      content:
        "Watch https://example.com/status every 15 minutes and tell me " +
        "when it changes. Do not keep checking it yourself.",
    },
  ],
});

console.log(JSON.stringify(result.messages.at(-1)?.content, null, 2));
console.log(
  `AgentCoffeeBreak client: ${clientId} (secret issued: ${Boolean(client.clientSecret)})`,
);
