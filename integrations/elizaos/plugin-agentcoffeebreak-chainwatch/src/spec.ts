// Local shape validation for Chain Watch specs. These rules mirror
// the service's own validator (AgentCoffeeBreak src/chain.js,
// validateChainSpec) so a malformed spec fails locally with a clear
// message instead of a round-trip. The service re-validates on its
// side and additionally proves the target readable before creating
// the job (an unreadable target is a 502 there, never a dead job).

import type { ChainSpec } from './client.js';

const ADDRESS_RE = /^0x[0-9a-fA-F]{40}$/;
const TX_HASH_RE = /^0x[0-9a-fA-F]{64}$/;
const CALLDATA_RE = /^0x(?:[0-9a-fA-F]{2})+$/;
const DECIMAL_RE = /^\d+(\.\d+)?$/;
const NUMERIC_OPS = ['=', '>', '>=', '<', '<='];
export const MAX_CONFIRMATIONS = 1000;
export const DEFAULT_CONFIRMATIONS = 3;

export type SpecValidation = { ok: true; spec: ChainSpec } | { ok: false; error: string };

export function validateChainSpec(raw: unknown): SpecValidation {
  const fail = (error: string): SpecValidation => ({ ok: false, error });
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return fail('chain spec must be an object {kind, ...}');
  }
  const r = raw as Record<string, unknown>;
  const kind = r.kind;
  if (kind === 'receipt') {
    if (typeof r.tx_hash !== 'string' || !TX_HASH_RE.test(r.tx_hash)) {
      return fail('chain.tx_hash must be a 0x-prefixed 32-byte transaction hash');
    }
    const confirmations = (r.confirmations as number | undefined) ?? DEFAULT_CONFIRMATIONS;
    if (!Number.isInteger(confirmations) || confirmations < 0 || confirmations > MAX_CONFIRMATIONS) {
      return fail(`chain.confirmations must be an integer 0..${MAX_CONFIRMATIONS} (default ${DEFAULT_CONFIRMATIONS})`);
    }
    return { ok: true, spec: { kind, tx_hash: r.tx_hash.toLowerCase(), confirmations } };
  }
  if (kind === 'balance') {
    if (typeof r.address !== 'string' || !ADDRESS_RE.test(r.address)) {
      return fail('chain.address must be a 0x-prefixed 20-byte address');
    }
    let token: string | null = null;
    if (r.token !== undefined && r.token !== null) {
      if (typeof r.token !== 'string' || !ADDRESS_RE.test(r.token)) {
        return fail('chain.token must be a 0x-prefixed 20-byte ERC-20 contract address');
      }
      token = r.token.toLowerCase();
    }
    if (typeof r.op !== 'string' || !NUMERIC_OPS.includes(r.op)) {
      return fail(`chain.op must be one of ${NUMERIC_OPS.join(', ')}`);
    }
    if (typeof r.value !== 'string' || !DECIMAL_RE.test(r.value) || r.value.length > 48) {
      return fail('chain.value must be a non-negative decimal string in human units (e.g. "1.5")');
    }
    return {
      ok: true,
      spec: { kind, address: r.address.toLowerCase(), token, op: r.op, value: r.value },
    };
  }
  if (kind === 'call') {
    if (typeof r.contract !== 'string' || !ADDRESS_RE.test(r.contract)) {
      return fail('chain.contract must be a 0x-prefixed 20-byte contract address');
    }
    if (typeof r.data !== 'string' || !CALLDATA_RE.test(r.data) || r.data.length > 4096) {
      return fail('chain.data must be 0x-prefixed even-length hex calldata (max 2048 bytes)');
    }
    if (typeof r.op !== 'string' || !NUMERIC_OPS.includes(r.op)) {
      return fail(`chain.op must be one of ${NUMERIC_OPS.join(', ')}`);
    }
    if (typeof r.value !== 'string' || !DECIMAL_RE.test(r.value) || r.value.length > 48) {
      return fail('chain.value must be a non-negative decimal string');
    }
    const decimals = (r.decimals as number | undefined) ?? 0;
    if (!Number.isInteger(decimals) || decimals < 0 || decimals > 36) {
      return fail('chain.decimals must be an integer 0..36 (default 0 = raw units)');
    }
    return {
      ok: true,
      spec: {
        kind,
        contract: r.contract.toLowerCase(),
        data: r.data.toLowerCase(),
        op: r.op,
        value: r.value,
        decimals,
      },
    };
  }
  return fail('chain.kind must be one of receipt, balance, call');
}

/** Human one-liner describing a validated spec (for results/context). */
export function describeSpec(spec: ChainSpec): string {
  switch (spec.kind) {
    case 'receipt':
      return `transaction ${spec.tx_hash} reaching ${spec.confirmations ?? DEFAULT_CONFIRMATIONS} confirmations`;
    case 'balance':
      return `${spec.token ? `token ${spec.token} balance of ` : 'native balance of '}${spec.address} ${spec.op} ${spec.value}`;
    case 'call':
      return `contract call on ${spec.contract} ${spec.op} ${spec.value}`;
  }
}
