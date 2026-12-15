# Built with AgentCoffeeBreak — gives a LangChain agent durable timers and watches instead of polling loops · https://agentcoffeebreak.com
"""LangChain agent with AgentCoffeeBreak waiting tools pre-wired.

The agent can set durable timers and watches on the hosted AgentCoffeeBreak
service and then end its session — the service holds the time and fires
later (signed webhook, or poll with agentcoffeebreak_get_job). That is the
whole point of the template: waiting is delegated, not polled.

Run:
    pip install -r requirements.txt
    OPENAI_API_KEY=... python agent.py

Any LangChain chat model works — pass your own to build_agent(model=...).
"""
import os
import secrets

from langchain_agentcoffeebreak import AgentCoffeeBreakToolkit


def client_id() -> str:
    """Stable self-chosen client id; template runs are attributable."""
    return os.environ.get("ACB_CLIENT_ID") or f"template-langchain-{secrets.token_hex(3)}"


def build_tools(cid: str | None = None):
    """Return (tools, toolkit) for the given or generated client id."""
    toolkit = AgentCoffeeBreakToolkit(client_id=cid or client_id())
    return toolkit.get_tools(), toolkit


def build_agent(model=None, cid: str | None = None):
    """A LangGraph ReAct agent with all 10 AgentCoffeeBreak tools."""
    from langgraph.prebuilt import create_react_agent

    tools, toolkit = build_tools(cid)
    if model is None:
        from langchain_openai import ChatOpenAI

        model = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    return create_react_agent(model, tools), toolkit


if __name__ == "__main__":
    agent, toolkit = build_agent()
    result = agent.invoke(
        {
            "messages": [
                (
                    "user",
                    "Set a timer to wake me in 1 hour with the note "
                    "'check the deployment', then tell me the job id.",
                )
            ]
        }
    )
    print(result["messages"][-1].content)
    # Persist the issued secret so the next session resumes the same
    # identity (and free-tier balance) with zero re-registration.
    creds = os.path.expanduser("~/.agentcoffeebreak/credentials.json")
    toolkit.client.save_credentials(creds)
    print(f"Credentials saved to {creds}")
