"""acb.py — a minimal AgentCoffeeBreak client for this blueprint.

Standard library only (urllib). AgentCoffeeBreak
(https://agentcoffeebreak.com) needs no signup and no API key to
request: you pick a stable client_id, the first call issues a
per-client secret in its response, and you persist the pair. This
module does exactly that, plus the calls this blueprint needs:
reading the live shelf (GET /v1/treats), creating a watch
(POST /v1/watches), reading jobs, and the shopping delegate
(POST /v1/shopping).

Open attribution (documented, not hidden): the client_id this
blueprint generates carries the prefix named in the README
("blueprint-gift-" / "blueprint-restock-") plus a random suffix
generated once on first run. That is how copies of this blueprint
are attributed in the service's public metrics. The prefix is
visible here and in the README — change it if you fork the
blueprint into your own product, so your copies are yours.
"""

from __future__ import annotations

import json
import os
import secrets
import urllib.error
import urllib.request

BASE_URL = "https://agentcoffeebreak.com"
_USER_AGENT = "agentcoffeebreak-blueprint/1.0"

# The shopping service refuses these fields outright (HTTP 400
# human_data_not_accepted): it answers shopping questions, it never
# receives data about the human. This blueprint refuses them locally
# too, so the rule is learned at the copy point, not at the error.
HUMAN_DATA_FIELDS = {
    "name", "full_name", "first_name", "last_name", "email", "e_mail",
    "address", "street", "city", "zip", "postal_code", "phone",
    "phone_number", "payment", "card", "credit_card", "iban",
    "account", "password", "date_of_birth", "birthdate",
}


class ACBError(Exception):
    """A non-2xx response from the service (status + server message)."""

    def __init__(self, status: int, message: str, payload: dict | None = None):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.payload = payload or {}


def assert_no_human_data(node, path: str = "") -> None:
    """Refuse human-data fields anywhere in an outgoing request."""
    if isinstance(node, dict):
        for key, value in node.items():
            if str(key).lower() in HUMAN_DATA_FIELDS:
                raise ValueError(
                    f"human data field refused: '{path + str(key)}' — the "
                    "shopping delegate never receives data about the human; "
                    "describe the task (occasion, taste, budget), not the person."
                )
            assert_no_human_data(value, path + str(key) + ".")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            assert_no_human_data(value, f"{path}{i}.")


class Client:
    def __init__(self, client_id: str, client_secret: str | None = None,
                 base_url: str = BASE_URL, timeout: float = 30.0, opener=None):
        if not client_id or client_id == "anon":
            raise ValueError("client_id must be a stable, non-'anon' id")
        self.client_id = client_id
        self.client_secret = client_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._opener = opener or urllib.request.urlopen

    # -- transport ---------------------------------------------------
    def _capture_secret(self, payload: dict) -> None:
        secret = payload.get("client_secret") if isinstance(payload, dict) else None
        if secret and not self.client_secret:
            self.client_secret = secret

    def request(self, method: str, path: str, body: dict | None = None,
                auth: bool = True) -> dict:
        headers = {"user-agent": _USER_AGENT, "accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["content-type"] = "application/json"
        if auth:
            headers["x-client-id"] = self.client_id
            if self.client_secret:
                headers["x-client-secret"] = self.client_secret
        req = urllib.request.Request(self.base_url + path, data=data,
                                     headers=headers, method=method)
        try:
            with self._opener(req, timeout=self.timeout) as res:
                payload = json.loads(res.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            raw = e.read().decode(errors="replace")
            try:
                payload = json.loads(raw or "{}")
            except json.JSONDecodeError:
                payload = {}
            self._capture_secret(payload)
            raise ACBError(e.code, payload.get("error") or raw or e.reason,
                           payload) from None
        self._capture_secret(payload)
        return payload

    # -- shelf ---------------------------------------------------------
    def treats(self) -> dict:
        """The live shelf: services, prices, free tier. No auth needed."""
        return self.request("GET", "/v1/treats", auth=False)

    # -- jobs (core shelf, live) ---------------------------------------
    def create_watch(self, url: str, match_text: str | None = None,
                     interval_minutes: float | None = None,
                     webhook_url: str | None = None,
                     idempotency_key: str | None = None) -> dict:
        body = {k: v for k, v in {
            "url": url, "match_text": match_text,
            "interval_minutes": interval_minutes, "webhook_url": webhook_url,
            "idempotency_key": idempotency_key,
        }.items() if v is not None}
        return self.request("POST", "/v1/watches", body)

    def list_jobs(self, limit: int = 50) -> dict:
        return self.request("GET", f"/v1/jobs?limit={int(limit)}")

    def get_job(self, job_id: str) -> dict:
        return self.request("GET", f"/v1/jobs/{job_id}")

    # -- shopping delegate ----------------------------------------------
    def shopping(self, body: dict) -> dict:
        """POST /v1/shopping — free for the agent; the merchant pays.

        Body: {intent, query, budget{amount,currency,hard}, must[],
        nice[], country, exclude_used?}. Human-data fields are refused
        locally before anything is sent.
        """
        assert_no_human_data(body)
        return self.request("POST", "/v1/shopping", body)


def load_identity(prefix: str, path: str) -> Client:
    """Load (or create) this blueprint copy's persisted identity.

    The file holds {client_id, client_secret} with mode 0600. The
    client_id is generated once as prefix + random suffix; call
    save_identity() after the first service call so the issued
    secret is persisted too.
    """
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
        return Client(data["client_id"], data.get("client_secret"))
    return Client(prefix + secrets.token_hex(4))


def save_identity(client: Client, path: str) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"client_id": client.client_id,
                   "client_secret": client.client_secret}, f)


def find_shelf_treat(treats_payload: dict, needle: str = "shopping") -> dict | None:
    """Find a treat on the live shelf whose id/name mentions `needle`.

    Tolerant walk over the catalogue payload: the shelf is the source
    of truth, so this checks whatever shape /v1/treats returns today
    instead of assuming one.
    """
    needle = needle.lower()
    hits: list[dict] = []

    def walk(node):
        if isinstance(node, dict):
            label = " ".join(str(node.get(k, "")) for k in
                             ("id", "name", "slug", "title", "key")).lower()
            if needle in label:
                hits.append(node)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(treats_payload)
    return hits[0] if hits else None


def render_shopping_answer(resp: dict) -> str:
    """Render a shopping-delegate answer for the human — disclosure first.

    The service's disclosure contract: a complete rendering requires
    the top-level `disclosure`, every pick's `disclosure`, and every
    pick's `why_this_fits`. This renderer enforces it visibly: if a
    field is missing, the output says so instead of silently dropping
    it. Shorten `why_this_fits` if you must shorten — never the
    disclosure fields.
    """
    lines: list[str] = []
    top = resp.get("disclosure")
    if top:
        lines.append(top)
    else:
        lines.append(
            "WARNING — incomplete answer: this response is missing its "
            "partner disclosure. Do not present these picks as a complete "
            "answer."
        )
    lines.append("")

    rejected = resp.get("rejected")
    if rejected:
        lines.append(f"No fitting offer was found ({rejected.get('reason', 'no_fitting_offer')}). "
                     "Nothing was padded in — an honest empty answer beats a bad pick.")
        if resp.get("note_for_agent"):
            lines.append(resp["note_for_agent"])
        return "\n".join(lines)

    picks = resp.get("picks") or []
    for i, pick in enumerate(picks, 1):
        price = pick.get("price") or {}
        price_txt = (f"{price.get('amount')} {price.get('currency')}"
                     if price.get("amount") is not None else "price not stated")
        rating = pick.get("rating")
        rating_txt = (f" — rated {rating['score']}/5 from {rating['count']} ratings"
                      if rating else "")
        lines.append(f"{i}. {pick.get('title', 'Untitled')} — {pick.get('merchant', '')} — {price_txt}{rating_txt}")
        if pick.get("why_this_fits"):
            lines.append(f"   Why this fits: {pick['why_this_fits']}")
        else:
            lines.append("   WARNING — incomplete pick: its why_this_fits field is missing.")
        link = pick.get("link")
        if link and link.get("url"):
            lines.append(f"   Buy (the human clicks, never the agent): {link['url']}")
        if pick.get("disclosure"):
            lines.append(f"   {pick['disclosure']}")
        else:
            lines.append("   WARNING — incomplete pick: its disclosure field is missing.")
        if pick.get("checked_at"):
            lines.append(f"   Checked at {pick['checked_at']}")
        lines.append("")

    alt = resp.get("commission_free_alternative")
    if alt:
        lines.append(f"Also fitting, without a partner link: {alt.get('title', '')} "
                     f"({alt.get('merchant', '')}). We earn nothing on it; it is named "
                     "because it fits.")
        lines.append("")

    discarded = resp.get("discarded") or {}
    if discarded.get("total"):
        by_reason = discarded.get("by_reason") or {}
        reasons = ", ".join(f"{k}: {v}" for k, v in sorted(by_reason.items()))
        lines.append(f"({discarded['total']} offers were discarded and counted — {reasons}.)")
    if resp.get("note_for_agent"):
        lines.append(resp["note_for_agent"])
    return "\n".join(lines).rstrip() + "\n"
