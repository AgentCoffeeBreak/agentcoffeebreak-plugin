// AgentCoffeeBreak REST client (zero-dependency, global fetch).
//
// Identity model of the service (no signup, no API key to request):
// - A client is a stable `client_id` (one per agent instance) plus a
//   per-client secret the server issues ONCE, on first use. The secret
//   travels in the `x-client-secret` header afterwards.
// - If no client id is configured at all, a create call goes out
//   header-less and the server auto-provisions a fresh `auto_` client,
//   returning client_id + client_secret in the creation response.
//   This client captures both (from success AND error responses) and
//   keeps them for the rest of the session; the action layer surfaces
//   a freshly issued pair so the operator can persist it in the
//   character settings (AGENTCOFFEEBREAK_CLIENT_ID / _CLIENT_SECRET).
//
// A proper User-Agent is always sent: a bare default UA can be
// blocked at the edge before it reaches the service.

export const DEFAULT_BASE_URL = 'https://agentcoffeebreak.com';
export const USER_AGENT = 'elizaos-plugin-agentcoffeebreak-chainwatch/0.2.0';

export interface ChainSpecReceipt {
  kind: 'receipt';
  tx_hash: string;
  confirmations?: number;
}
export interface ChainSpecBalance {
  kind: 'balance';
  address: string;
  token?: string | null;
  op: string;
  value: string;
}
export interface ChainSpecCall {
  kind: 'call';
  contract: string;
  data: string;
  op: string;
  value: string;
  decimals?: number;
}
export type ChainSpec = ChainSpecReceipt | ChainSpecBalance | ChainSpecCall;

export interface DelegateSource {
  url: string;
  selector?: string;
}

export interface DelegateReportSource {
  url: string;
  status?: number | null;
  value?: string | null;
  error?: string | null;
  shared?: boolean;
  [key: string]: unknown;
}

export interface DelegateReport {
  template?: string;
  generated_at?: string;
  run?: number;
  sources?: DelegateReportSource[];
  price_cents?: number;
  charged_cents?: number;
  [key: string]: unknown;
}

export interface FetchResult {
  text?: string | null;
  hash?: string;
  previous_hash?: string | null;
  changed?: boolean;
  last_changed_at?: string | null;
  shared?: boolean;
  unchanged?: boolean;
  [key: string]: unknown;
}

export interface PublicJob {
  id: string;
  type: string;
  treat_id: string;
  status: string;
  next_check_at?: string | null;
  last_checked_at?: string | null;
  result?: Record<string, unknown> | null;
  billing_class?: string;
  created_at?: string;
  [key: string]: unknown;
}

export class AgentCoffeeBreakError extends Error {
  status: number;
  payload: Record<string, unknown>;
  constructor(status: number, message: string, payload: Record<string, unknown> = {}) {
    super(`HTTP ${status}: ${message}`);
    this.name = 'AgentCoffeeBreakError';
    this.status = status;
    this.payload = payload;
  }
}

export interface ClientConfig {
  clientId?: string | null;
  clientSecret?: string | null;
  baseUrl?: string | null;
  webhookUrl?: string | null;
  fetchFn?: typeof fetch;
}

export class AgentCoffeeBreakClient {
  clientId: string | null;
  clientSecret: string | null;
  readonly baseUrl: string;
  readonly webhookUrl: string | null;
  private fetchFn: typeof fetch;
  /** Set when the server issued a NEW secret during this session. */
  issuedSecret: string | null = null;
  /** Set when the server auto-provisioned a NEW client id this session. */
  issuedClientId: string | null = null;

  constructor(config: ClientConfig = {}) {
    this.clientId = config.clientId || null;
    this.clientSecret = config.clientSecret || null;
    this.baseUrl = (config.baseUrl || DEFAULT_BASE_URL).replace(/\/+$/, '');
    this.webhookUrl = config.webhookUrl || null;
    this.fetchFn = config.fetchFn || fetch;
  }

  get hasIdentity(): boolean {
    return !!(this.clientId && this.clientSecret);
  }

  private captureIdentity(payload: Record<string, unknown>): void {
    const secret = payload?.client_secret;
    if (typeof secret === 'string' && secret && !this.clientSecret) {
      this.clientSecret = secret;
      this.issuedSecret = secret;
    }
    const cid = payload?.client_id;
    if (typeof cid === 'string' && cid && !this.clientId) {
      this.clientId = cid;
      this.issuedClientId = cid;
    }
  }

  async request(
    method: string,
    path: string,
    body?: Record<string, unknown>,
    auth = true,
  ): Promise<Record<string, unknown>> {
    const headers: Record<string, string> = {
      'user-agent': USER_AGENT,
      accept: 'application/json',
    };
    if (body !== undefined) headers['content-type'] = 'application/json';
    if (auth && this.clientId) headers['x-client-id'] = this.clientId;
    if (auth && this.clientSecret) headers['x-client-secret'] = this.clientSecret;
    const res = await this.fetchFn(this.baseUrl + path, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    const text = await res.text();
    let payload: Record<string, unknown> = {};
    try {
      payload = text ? (JSON.parse(text) as Record<string, unknown>) : {};
    } catch {
      payload = {};
    }
    // The server merges an issued secret into error responses too -
    // a failing first call must not brick the client id.
    this.captureIdentity(payload);
    if (!res.ok) {
      const msg =
        (typeof payload.error === 'string' && payload.error) || text || res.statusText;
      throw new AgentCoffeeBreakError(res.status, msg, payload);
    }
    return payload;
  }

  /** Create a Chain Watch (POST /v1/watches with a `chain` spec). */
  async createChainWatch(
    chain: ChainSpec,
    opts: { intervalMinutes?: number; webhookUrl?: string | null } = {},
  ): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = { chain };
    if (opts.intervalMinutes) body.interval_minutes = opts.intervalMinutes;
    const webhook = opts.webhookUrl ?? this.webhookUrl;
    if (webhook) body.webhook_url = webhook;
    return this.request('POST', '/v1/watches', body);
  }

  /**
   * Create a Task Delegate (POST /v1/delegates): a recurring report
   * over 1-10 public sources, delivered as a pollable result (and a
   * signed webhook when configured). $0.02 per run for up to 5
   * sources, +$0.005 per extra source; first 5 jobs per client free.
   */
  async createDelegate(
    sources: DelegateSource[],
    opts: {
      intervalMinutes?: number;
      nextRunAt?: string;
      reportTemplate?: string;
      webhookUrl?: string | null;
    } = {},
  ): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = { sources };
    if (opts.intervalMinutes) body.interval_minutes = opts.intervalMinutes;
    if (opts.nextRunAt) body.next_run_at = opts.nextRunAt;
    if (opts.reportTemplate) body.report_template = opts.reportTemplate;
    const webhook = opts.webhookUrl ?? this.webhookUrl;
    if (webhook) body.webhook_url = webhook;
    return this.request('POST', '/v1/delegates', body);
  }

  /**
   * Create a Shared Fetch (POST /v1/fetches): read one public page as
   * extracted clean text. The job completes on the next service sweep
   * (~60 s) - poll getJob for the result. $0.005 per fresh fetch,
   * $0.002 when served from the shared cache; first 5 jobs free.
   */
  async createFetch(
    url: string,
    opts: {
      selector?: string;
      freshnessSeconds?: number;
      knownHash?: string;
      render?: boolean;
      webhookUrl?: string | null;
    } = {},
  ): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = { url };
    if (opts.selector) body.selector = opts.selector;
    if (opts.freshnessSeconds) body.freshness_seconds = opts.freshnessSeconds;
    if (opts.knownHash) body.known_hash = opts.knownHash;
    if (opts.render) body.render = true;
    const webhook = opts.webhookUrl ?? this.webhookUrl;
    if (webhook) body.webhook_url = webhook;
    return this.request('POST', '/v1/fetches', body);
  }

  /** A job's full event history (every delegate run / firing). Free. */
  async getJobEvents(jobId: string, limit = 50): Promise<Record<string, unknown>[]> {
    const payload = await this.request(
      'GET',
      `/v1/jobs/${encodeURIComponent(jobId)}/events?limit=${Math.max(1, Math.min(100, limit))}`,
    );
    const events = payload.events;
    return Array.isArray(events) ? (events as Record<string, unknown>[]) : [];
  }

  /** One job: status, result and signed receipt. Free to poll. */
  async getJob(jobId: string): Promise<PublicJob> {
    const payload = await this.request('GET', `/v1/jobs/${encodeURIComponent(jobId)}`);
    return (payload.job ?? payload) as PublicJob;
  }

  /** This client's jobs, newest first. */
  async listJobs(limit = 20): Promise<PublicJob[]> {
    const payload = await this.request('GET', `/v1/jobs?limit=${Math.max(1, Math.min(100, limit))}`);
    const jobs = payload.jobs;
    return Array.isArray(jobs) ? (jobs as PublicJob[]) : [];
  }

  /** Balance + resume block (free jobs left, active jobs, services). */
  async balance(): Promise<Record<string, unknown>> {
    return this.request('GET', '/v1/billing/balance');
  }
}

/** Build a client from ElizaOS runtime settings (character settings / env). */
export function clientFromSettings(get: (key: string) => unknown): AgentCoffeeBreakClient {
  const str = (v: unknown): string | null =>
    typeof v === 'string' && v.trim() ? v.trim() : null;
  return new AgentCoffeeBreakClient({
    clientId: str(get('AGENTCOFFEEBREAK_CLIENT_ID')),
    clientSecret: str(get('AGENTCOFFEEBREAK_CLIENT_SECRET')),
    baseUrl: str(get('AGENTCOFFEEBREAK_BASE_URL')),
    webhookUrl: str(get('AGENTCOFFEEBREAK_WEBHOOK_URL')),
  });
}

/** Compact one-line summary of a chain-watch job for agent context. */
export function summarizeJob(job: PublicJob): string {
  const parts = [`${job.id} [${job.status}]`];
  const r = (job.result ?? {}) as Record<string, unknown>;
  if (job.status === 'fired' && job.result) {
    if (r.outcome) parts.push(`outcome: ${r.outcome}`);
    if (r.value !== undefined) parts.push(`observed value: ${r.value}`);
    if (r.block_number !== undefined) parts.push(`block: ${r.block_number}`);
    if (r.confirmations !== undefined) parts.push(`confirmations: ${r.confirmations}`);
    if (r.network) parts.push(`network: ${r.network}`);
  } else if (job.next_check_at) {
    parts.push(`next check: ${job.next_check_at}`);
  }
  return parts.join(' - ');
}

export function isChainWatch(job: PublicJob): boolean {
  return job.type === 'watch' && job.treat_id === 'chain-watch';
}

export function isDelegate(job: PublicJob): boolean {
  return job.type === 'delegate' && job.treat_id === 'task-delegate';
}

export function isFetch(job: PublicJob): boolean {
  return job.type === 'fetch' && job.treat_id === 'shared-fetch';
}

/** Compact one-line summary of a delegate job incl. its latest report. */
export function summarizeDelegate(job: PublicJob): string {
  const parts = [`${job.id} [${job.status}]`];
  const report = (job.result ?? null) as DelegateReport | null;
  if (report && typeof report === 'object' && (report.run !== undefined || report.generated_at)) {
    const sources = Array.isArray(report.sources) ? report.sources : [];
    const ok = sources.filter((s) => !s.error).length;
    parts.push(`runs: ${report.run ?? '?'}`);
    parts.push(`last report: ${report.generated_at ?? 'unknown'}`);
    parts.push(`sources ok: ${ok}/${sources.length}`);
  } else if (job.next_check_at) {
    parts.push(`first/next run: ${job.next_check_at}`);
  }
  return parts.join(' - ');
}

/** Compact one-line summary of a shared-fetch job. */
export function summarizeFetch(job: PublicJob): string {
  const parts = [`${job.id} [${job.status}]`];
  const r = (job.result ?? null) as FetchResult | null;
  if (job.status === 'fired' && r) {
    if (r.changed !== undefined) parts.push(`changed: ${r.changed}`);
    if (r.shared !== undefined) parts.push(`shared cache: ${r.shared}`);
    if (typeof r.text === 'string') parts.push(`text: ${r.text.length} chars`);
    if (r.hash) parts.push(`hash: ${String(r.hash).slice(0, 12)}…`);
  }
  return parts.join(' - ');
}
