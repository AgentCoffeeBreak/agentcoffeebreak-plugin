// Local input validation for the Task Delegate + Shared Fetch
// actions. Mirrors the service-side rules (POST /v1/delegates and
// POST /v1/fetches in the public OpenAPI) so malformed requests fail
// locally with the same intent instead of burning a round-trip:
// - sources: 1..10 items, each a public http(s) URL (<= 2048 chars),
//   optional selector string
// - delegate interval: 5..1440 minutes
// - fetch freshness_seconds: 30..86400; known_hash: sha256 hex
// URL *reachability* and private-address rejection stay server-side
// (the service refuses private/localhost targets at fetch time).

import type { DelegateSource } from './client.js';

export type Validation<T> = { ok: true; value: T } | { ok: false; error: string };

const URL_RE = /https?:\/\/[^\s<>"')\]]+/gi;

function cleanUrl(raw: unknown): string | null {
  if (typeof raw !== 'string') return null;
  const url = raw.trim().replace(/[.,;]+$/, '');
  if (!url || url.length > 2048) return null;
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return null;
    if (!parsed.hostname) return null;
    return url;
  } catch {
    return null;
  }
}

/** Extract every http(s) URL literally present in a text (never invented). */
export function extractUrls(text: string): string[] {
  const found = text.match(URL_RE) ?? [];
  const out: string[] = [];
  for (const f of found) {
    const u = cleanUrl(f);
    if (u && !out.includes(u)) out.push(u);
  }
  return out;
}

export function validateDelegateSources(
  input: unknown,
): Validation<DelegateSource[]> {
  if (!Array.isArray(input) || input.length === 0) {
    return { ok: false, error: 'sources must be a non-empty array of {url} items' };
  }
  if (input.length > 10) {
    return { ok: false, error: 'at most 10 sources per delegate' };
  }
  const out: DelegateSource[] = [];
  for (const item of input) {
    const raw =
      typeof item === 'string'
        ? item
        : (item as Record<string, unknown> | null)?.url;
    const url = cleanUrl(raw);
    if (!url) {
      return { ok: false, error: `invalid source URL: ${JSON.stringify(raw)?.slice(0, 80)}` };
    }
    const selector =
      item && typeof item === 'object'
        ? (item as Record<string, unknown>).selector
        : undefined;
    const src: DelegateSource = { url };
    if (selector !== undefined) {
      if (typeof selector !== 'string' || !selector.trim() || selector.length > 200) {
        return { ok: false, error: `invalid selector for ${url}` };
      }
      src.selector = selector.trim();
    }
    if (!out.some((s) => s.url === url)) out.push(src);
  }
  return { ok: true, value: out };
}

export function validateDelegateInterval(minutes: unknown): Validation<number> {
  if (minutes === undefined || minutes === null) return { ok: true, value: 1440 };
  if (typeof minutes !== 'number' || !Number.isInteger(minutes) || minutes < 5 || minutes > 1440) {
    return { ok: false, error: 'interval_minutes must be an integer between 5 and 1440' };
  }
  return { ok: true, value: minutes };
}

/**
 * Parse a recurring interval out of plain user text ("every 6 hours",
 * "daily", "every morning"). Returns minutes or null when the text
 * names no interval (the caller then defaults to 1440 = daily).
 */
export function parseIntervalMinutes(text: string): number | null {
  const m = text.match(/every\s+(\d+)\s*(minutes?|mins?|hours?|hrs?|days?)\b/i);
  if (m) {
    const n = parseInt(m[1], 10);
    const unit = m[2].toLowerCase();
    const mins = unit.startsWith('min') ? n : unit.startsWith('h') ? n * 60 : n * 1440;
    return Math.max(5, Math.min(1440, mins));
  }
  if (/\b(hourly|every hour)\b/i.test(text)) return 60;
  if (/\b(daily|every day|each day|every morning|each morning|morning digest)\b/i.test(text)) return 1440;
  return null;
}

export interface FetchInput {
  url: string;
  selector?: string;
  freshnessSeconds?: number;
  knownHash?: string;
}

export function validateFetchInput(input: Record<string, unknown>): Validation<FetchInput> {
  const url = cleanUrl(input.url);
  if (!url) return { ok: false, error: 'url must be a public http(s) URL (max 2048 chars)' };
  const out: FetchInput = { url };
  if (input.selector !== undefined) {
    if (typeof input.selector !== 'string' || !input.selector.trim() || input.selector.length > 200) {
      return { ok: false, error: 'selector must be a non-empty string (#id, .class or tag)' };
    }
    out.selector = input.selector.trim();
  }
  if (input.freshnessSeconds !== undefined) {
    const f = input.freshnessSeconds;
    if (typeof f !== 'number' || !Number.isInteger(f) || f < 30 || f > 86400) {
      return { ok: false, error: 'freshness_seconds must be an integer between 30 and 86400' };
    }
    out.freshnessSeconds = f;
  }
  if (input.knownHash !== undefined) {
    if (typeof input.knownHash !== 'string' || !/^[0-9a-f]{64}$/i.test(input.knownHash)) {
      return { ok: false, error: 'known_hash must be a sha256 hex string' };
    }
    out.knownHash = input.knownHash.toLowerCase();
  }
  return { ok: true, value: out };
}

/** Honest per-run price line for a delegate with N sources. */
export function delegatePriceLine(sourceCount: number): string {
  const cents = 2 + Math.max(0, sourceCount - 5) * 0.5;
  return `$${cents.toFixed(2)} per run (${sourceCount} source${sourceCount === 1 ? '' : 's'})`;
}

export function describeSources(sources: DelegateSource[]): string {
  return sources.map((s) => (s.selector ? `${s.url} (${s.selector})` : s.url)).join(', ');
}
