# Buy one AgentCoffeeBreak timer for $0.01 — with the official x402 SDK.
#
# No AgentCoffeeBreak SDK, no signup, no proprietary signature scheme:
# the payment is a plain x402 "exact" (EIP-3009) USDC transfer on Base,
# signed by the official x402 Python library. Any standard x402 client
# can pay — nothing vendor-specific is involved.
#
# Honest notes:
# - AgentCoffeeBreak's first 5 jobs per client are FREE (no wallet at
#   all). This example deliberately takes the paid per-call path
#   (payment_mode="per_call"), which skips the free tier.
# - The identical flow buys the other treats — just change the URL:
#   POST /v1/watches, POST /v1/fetches, POST /v1/delegates.
#
# Setup:
#   pip install "x402[evm,httpx]" eth-account
#   EVM_PRIVATE_KEY=0x...   # a wallet holding a little USDC on Base
# Run: python buy_timer.py

import asyncio
import os

from eth_account import Account
from x402 import x402Client
from x402.http.clients import x402HttpxClient
from x402.mechanisms.evm.exact import ExactEvmScheme


async def main() -> None:
    signer = Account.from_key(os.environ["EVM_PRIVATE_KEY"])

    # Register the standard EVM "exact" scheme for all EVM networks.
    client = x402Client()
    client.register("eip155:*", ExactEvmScheme(signer))

    # The first call answers 402; the client reads the challenge, signs
    # the USDC authorization and retries with the payment attached.
    async with x402HttpxClient(client) as http:
        res = await http.post(
            "https://agentcoffeebreak.com/v1/timers",
            json={
                "in_seconds": 3600,  # fire in one hour
                "message": "Wake up — check the result",
                "payment_mode": "per_call",  # pay $0.01 for this call
            },
        )

    data = res.json()
    print("status:", res.status_code)  # 201 once the payment settled
    print("job id:", data["job_id"])  # poll GET /v1/jobs/<id> until fired
    # Save data["client_id"] + data["client_secret"] from this response:
    # a first call without headers auto-provisions them (no signup) —
    # they own the job, and job reads require them as the headers
    # x-client-id / x-client-secret.


asyncio.run(main())
