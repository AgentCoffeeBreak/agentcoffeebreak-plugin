#!/usr/bin/env python3
# Built with AgentCoffeeBreak — watches web pages and feeds for changes and wakes the agent with the diff · https://agentcoffeebreak.com
"""Competitor & News Monitor — a complete, runnable page-monitoring agent.

What it does: it registers AgentCoffeeBreak watches on a list of web
pages (competitor pricing pages, news pages, changelogs — anything
public) plus one scheduled Task Delegate digest over the same pages,
and tells you when something changes:

  * a page watch fires the moment the page's content hash changes —
    the agent then reads the new version through Shared Fetch and
    sends you a short change summary (status, excerpt, old/new hash);
  * the delegate delivers a fixed-format digest on your interval —
    per page: HTTP status, whether its condition matched, and the
    first characters of the current text — which this agent formats
    into a compact summary for you.

Honest mechanics: the service fetches plain HTML (no JavaScript
rendering, no logins) and does NOT summarise with an LLM. The
"summaries" here are deterministic excerpts of what actually changed
or what the digest found — nothing is paraphrased or invented.

The watching is done by the hosted AgentCoffeeBreak service (paid
backend — first 5 jobs per client are free; see README.md for the
full price disclosure). This agent is the thin local half: it creates
the jobs once, then polls their status and notifies you (log line,
plus an optional POST to your own notify webhook). If you would
rather be pushed to, set "service_webhook_url" in the config and the
service delivers fires directly — then this agent only needs to run
for setup and for the digest/fetch summaries.

Run:
    pip install -r requirements.txt
    cp config.example.json config.json   # edit the page list
    python agent.py --setup              # create watches + delegate once
    python agent.py                      # poll + notify loop
    python agent.py --once               # a single poll pass (cron-friendly)
    python agent.py --dry-run            # offline: print the plan, create nothing
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATTRIBUTION_PREFIX = "blueprint-news-monitor-"

DEFAULTS = {
    "poll_seconds": 60,
    "watch_interval_minutes": 60,
    "delegate_interval_minutes": 360,
    "notify_webhook_url": None,   # YOUR endpoint; the agent POSTs summaries there
    "service_webhook_url": None,  # if set, the service pushes fires here directly
    "rearm_watches": True,        # a fired page watch is replaced so monitoring continues
    "fetch_wait_seconds": 120,    # how long to wait for a change-fetch to complete
    "pages": [],
}


# ---------------------------------------------------------------- config
def load_config(path: str | Path) -> dict:
    path = Path(path)
    if not path.is_file():
        if path.name == "config.json" and (HERE / "config.example.json").is_file():
            raise SystemExit(
                "config.json not found — copy config.example.json to config.json and edit it."
            )
        raise SystemExit(f"config file not found: {path}")
    cfg = {**DEFAULTS, **json.loads(path.read_text())}
    pages = cfg.get("pages") or []
    if not pages:
        raise SystemExit("config has no pages — nothing to monitor.")
    labels = set()
    for p in pages:
        validate_page(p)
        if p["label"] in labels:
            raise SystemExit(f"duplicate page label: {p['label']!r}")
        labels.add(p["label"])
    for key in ("watch_interval_minutes", "delegate_interval_minutes"):
        v = cfg[key]
        if not isinstance(v, int) or v < 5 or v > 1440:
            raise SystemExit(f"{key} must be an integer 5..1440")
    cfg["pages"] = pages
    return cfg


def validate_page(p: dict) -> None:
    if not isinstance(p.get("label"), str) or not p["label"]:
        raise ValueError("each page needs a non-empty 'label'")
    url = p.get("url")
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        raise ValueError(f"page {p.get('label')!r}: 'url' must be a public http(s) URL")
    if p.get("selector") is not None and not isinstance(p["selector"], str):
        raise ValueError(f"page {p['label']!r}: 'selector' must be a string like '#price'")


def watch_args(page: dict, cfg: dict) -> dict:
    """create_watch arguments for one page: fire when the content changes."""
    args: dict = {
        "url": page["url"],
        "condition": {"field": "hash", "op": "changed"},
        "interval_minutes": cfg["watch_interval_minutes"],
    }
    if page.get("selector"):
        args["selector"] = page["selector"]
    if cfg.get("service_webhook_url"):
        args["webhook_url"] = cfg["service_webhook_url"]
    return args


def delegate_sources(cfg: dict) -> list[dict]:
    sources = []
    for p in cfg["pages"]:
        src: dict = {"url": p["url"]}
        if p.get("selector"):
            src["selector"] = p["selector"]
        sources.append(src)
    return sources


# ---------------------------------------------------------------- client
def client_id() -> str:
    return os.environ.get("ACB_CLIENT_ID") or f"{ATTRIBUTION_PREFIX}{secrets.token_hex(3)}"


def credentials_path() -> Path:
    return Path(os.environ.get("ACB_CREDENTIALS_PATH", HERE / ".acb_credentials.json"))


def make_client():
    """Build the published adapter client, resuming saved credentials
    (stable client id per install — see the price watcher blueprint
    for the same pattern)."""
    from langchain_agentcoffeebreak import AgentCoffeeBreak  # published adapter (PyPI)

    path = credentials_path()
    if path.is_file():
        return AgentCoffeeBreak.from_credentials(str(path))
    return AgentCoffeeBreak(client_id())


# ---------------------------------------------------------------- state
def load_state(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text())
    return {"watches": {}, "delegate_id": None, "notified_fires": [], "last_delegate_run": 0}


def save_state(path: Path, state: dict) -> None:
    path.write_text(json.dumps(state, indent=2))


# ---------------------------------------------------------------- notify
def notify(cfg: dict, text: str, poster=None) -> None:
    print(f"[news-monitor] {text}", flush=True)
    url = cfg.get("notify_webhook_url")
    if not url:
        return
    poster = poster or _post_json
    try:
        poster(url, {"source": "competitor-news-monitor", "text": text})
    except Exception as exc:  # a dead notify endpoint must not kill the monitor
        print(f"[news-monitor] notify webhook failed: {exc}", file=sys.stderr)


def _post_json(url: str, payload: dict) -> None:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"content-type": "application/json", "user-agent": "competitor-news-monitor/1.0"},
    )
    with urllib.request.urlopen(req, timeout=15):
        pass


# ---------------------------------------------------------------- core
def setup_jobs(client, cfg: dict, state: dict) -> dict:
    """Create one change-watch per page and the digest delegate."""
    pages = {p["label"]: p for p in cfg["pages"]}
    for label, page in pages.items():
        if label not in state["watches"]:
            job = client.create_watch(**watch_args(page, cfg))
            state["watches"][label] = job["id"]
            print(f"watch created: {label} -> {job['id']}")
    if not state.get("delegate_id"):
        job = client.create_delegate(
            sources=delegate_sources(cfg),
            interval_minutes=cfg["delegate_interval_minutes"],
            **({"webhook_url": cfg["service_webhook_url"]} if cfg.get("service_webhook_url") else {}),
        )
        state["delegate_id"] = job["id"]
        print(f"delegate created: digest every {cfg['delegate_interval_minutes']} min -> {job['id']}")
    return state


def _excerpt(text: str | None, limit: int = 300) -> str:
    if not text:
        return "(no readable text extracted)"
    flat = " ".join(text.split())
    return flat[:limit] + ("…" if len(flat) > limit else "")


def fetch_change_summary(client, cfg: dict, page: dict, sleeper=time.sleep) -> str:
    """Fetch the changed page via Shared Fetch and summarise the change."""
    job = client.create_fetch(url=page["url"],
                              **({"selector": page["selector"]} if page.get("selector") else {}))
    deadline = cfg["fetch_wait_seconds"]
    waited = 0
    result = None
    while waited <= deadline:
        got = client.get_job(job["id"])
        if got.get("status") == "fired":
            result = got.get("result") or {}
            break
        sleeper(5)
        waited += 5
    if result is None:
        return (f"CHANGE '{page['label']}' ({page['url']}): the watch fired, but the "
                f"confirmation fetch did not finish within {deadline}s — check the job later.")
    old = (result.get("previous_hash") or "?")[:12]
    new = (result.get("hash") or "?")[:12]
    return (f"CHANGE '{page['label']}' ({page['url']}): page changed "
            f"(hash {old} -> {new}, HTTP {result.get('status')}). "
            f"Current text begins: {_excerpt(result.get('text'))}")


def format_digest(cfg: dict, report: dict) -> str:
    labels = {p["url"]: p["label"] for p in cfg["pages"]}
    lines = [f"DIGEST run #{report.get('run')} ({report.get('generated_at')}):"]
    for src in report.get("sources", []):
        label = labels.get(src.get("url"), src.get("url"))
        if src.get("error"):
            lines.append(f"  - {label}: FETCH ERROR {src['error']}")
            continue
        matched = src.get("condition_matched")
        lines.append(
            f"  - {label}: HTTP {src.get('status')}"
            + ("" if matched is None else f", condition matched: {'yes' if matched else 'no'}")
            + f" — {_excerpt(src.get('value'), 200)}"
        )
    return "\n".join(lines)


def poll_once(client, cfg: dict, state: dict, poster=None, sleeper=time.sleep) -> list[str]:
    """One pass: fired page watches -> change summaries; a new delegate
    report -> a digest. Returns the notifications produced."""
    notes: list[str] = []
    pages = {p["label"]: p for p in cfg["pages"]}
    for label, job_id in list(state["watches"].items()):
        if job_id in state["notified_fires"]:
            continue
        job = client.get_job(job_id)
        if job.get("status") != "fired":
            continue
        state["notified_fires"].append(job_id)
        text = fetch_change_summary(client, cfg, pages[label], sleeper=sleeper)
        if cfg.get("rearm_watches"):
            new_job = client.create_watch(**watch_args(pages[label], cfg))
            state["watches"][label] = new_job["id"]
            text += f" (watch re-armed as {new_job['id']})"
        notify(cfg, text, poster=poster)
        notes.append(text)
    if state.get("delegate_id"):
        job = client.get_job(state["delegate_id"])
        report = job.get("result") or {}
        run = report.get("run") or 0
        if run > state["last_delegate_run"]:
            state["last_delegate_run"] = run
            text = format_digest(cfg, report)
            notify(cfg, text, poster=poster)
            notes.append(text)
    return notes


def dry_run(cfg: dict) -> None:
    plan = {
        "client_id": f"{ATTRIBUTION_PREFIX}<random> (or your ACB_CLIENT_ID)",
        "watches": [
            {"page": p["label"], "args": watch_args(p, cfg)} for p in cfg["pages"]
        ],
        "delegate": {
            "sources": delegate_sources(cfg),
            "interval_minutes": cfg["delegate_interval_minutes"],
        },
    }
    print(json.dumps(plan, indent=2))
    print("DRY RUN - nothing was created. The first 5 jobs per client are free.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(HERE / "config.json"))
    parser.add_argument("--setup", action="store_true", help="create jobs, then exit")
    parser.add_argument("--once", action="store_true", help="setup (if needed) + one poll pass")
    parser.add_argument("--dry-run", action="store_true", help="print the plan, create nothing")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    if args.dry_run:
        dry_run(cfg)
        return 0

    state_path = HERE / ".news-monitor-state.json"
    state = load_state(state_path)
    client = make_client()
    state = setup_jobs(client, cfg, state)
    save_state(state_path, state)
    if getattr(client, "client_secret", None):
        client.save_credentials(str(credentials_path()))
    if args.setup:
        print(f"setup done: {len(state['watches'])} watch(es) + 1 delegate active. Balance:")
        print(json.dumps(client.balance(), indent=2))
        return 0
    if args.once:
        poll_once(client, cfg, state)
        save_state(state_path, state)
        return 0
    print(f"monitoring {len(state['watches'])} page(s); poll every {cfg['poll_seconds']}s. Ctrl-C to stop.")
    while True:
        try:
            poll_once(client, cfg, state)
            save_state(state_path, state)
        except KeyboardInterrupt:
            return 0
        except Exception as exc:  # keep the monitor alive across transient errors
            print(f"[news-monitor] poll error: {exc}", file=sys.stderr)
        time.sleep(cfg["poll_seconds"])


if __name__ == "__main__":
    raise SystemExit(main())
