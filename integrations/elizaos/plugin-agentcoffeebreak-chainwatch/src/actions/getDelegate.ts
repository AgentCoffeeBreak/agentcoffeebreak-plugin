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
  isDelegate,
  summarizeDelegate,
  type DelegateReport,
  type PublicJob,
} from '../client.js';

const JOB_ID_RE = /job_[A-Za-z0-9]+/;

function reportLines(job: PublicJob): string[] {
  const report = (job.result ?? null) as DelegateReport | null;
  if (!report || typeof report !== 'object' || !Array.isArray(report.sources)) {
    return ['No report has been delivered yet - the first run happens at the next scheduled time.'];
  }
  const lines = [
    `Latest report (run ${report.run ?? '?'}, generated ${report.generated_at ?? 'unknown'}):`,
  ];
  for (const s of report.sources) {
    if (s.error) {
      lines.push(`- ${s.url} - ERROR: ${s.error}`);
    } else {
      const excerpt = (s.value ?? '').replace(/\s+/g, ' ').trim().slice(0, 200);
      lines.push(`- ${s.url} - HTTP ${s.status ?? '?'}${s.shared ? ' (shared fetch)' : ''}: ${excerpt}`);
    }
  }
  return lines;
}

export const getDelegateAction: Action = {
  name: 'GET_DELEGATE',
  similes: ['CHECK_DELEGATE', 'DELEGATE_STATUS', 'GET_DIGEST', 'GET_REPORT'],
  description:
    'Read an AgentCoffeeBreak Task Delegate job and its latest delivered report (free to poll). ' +
    'With a job id in the message, returns that delegate: schedule status, run count and the latest report with a per-source excerpt or error. ' +
    'Without a job id, lists this client\'s delegates. Full report history stays retrievable via the job events on the service.',
  validate: async (_runtime: IAgentRuntime, message: Memory) => {
    const text = message.content?.text || '';
    return (
      JOB_ID_RE.test(text) ||
      (/\b(status|report|digest|result|latest)\b/i.test(text) && /\b(delegate|digest|report)\b/i.test(text))
    );
  },
  handler: async (
    runtime: IAgentRuntime,
    message: Memory,
    _state?: State,
    _options?: Record<string, unknown>,
    callback?: HandlerCallback,
  ) => {
    const done = async (text: string, success = true, data?: Record<string, unknown>) => {
      if (callback) await callback({ text, actions: ['GET_DELEGATE'] });
      return { success, text, data, error: success ? undefined : text };
    };
    const client = clientFromSettings((k) => runtime.getSetting(k));
    if (!client.clientId) {
      return done(
        'No AgentCoffeeBreak client is configured or was provisioned in this session yet - create a delegate first (CREATE_DELEGATE), or set AGENTCOFFEEBREAK_CLIENT_ID / AGENTCOFFEEBREAK_CLIENT_SECRET.',
        false,
      );
    }
    const text = message.content?.text || '';
    const m = text.match(JOB_ID_RE);
    try {
      if (m) {
        const job = await client.getJob(m[0]);
        if (!isDelegate(job)) {
          return done(`Job ${job.id} is not a delegate (type: ${job.type}).`, false);
        }
        return done([`Task Delegate ${summarizeDelegate(job)}`, ...reportLines(job)].join('\n'), true, { job });
      }
      const jobs = (await client.listJobs(20)).filter(isDelegate);
      if (!jobs.length) return done('This client has no delegates yet.');
      const lines = jobs.map((j) => `- ${summarizeDelegate(j)}`);
      return done(`Your delegates:\n${lines.join('\n')}`, true, { jobs });
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      return done(`Could not read delegate state from AgentCoffeeBreak: ${msg}`, false);
    }
  },
  examples: [
    [
      {
        name: '{{user1}}',
        content: { text: 'Show me the latest digest report of delegate job_abc123' },
      },
      {
        name: '{{agent}}',
        content: {
          text: 'Task Delegate job_abc123 [pending] - runs: 3 - last report: 2026-12-12T07:00:00Z - sources ok: 4/4\nLatest report (run 3, generated 2026-12-12T07:00:00Z):\n- https://hnrss.org/frontpage - HTTP 200: ...',
          actions: ['GET_DELEGATE'],
        },
      },
    ],
  ] as ActionExample[][],
};

export default getDelegateAction;
