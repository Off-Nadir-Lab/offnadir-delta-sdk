"""LangChain agent that uses the Off-Nadir Delta MCP server for one of the five jobs.

Install:  pip install langchain langgraph langchain-mcp-adapters langchain-anthropic
Run:      export OFFNADIR_DELTA_API_KEY=ond_... ANTHROPIC_API_KEY=...
          python with_langchain.py maritime-watch

MODEL takes any "provider:model" string that LangChain's init_chat_model accepts
(default anthropic:claude-sonnet-5-5); install that provider's package instead.
"""

import asyncio
import os
import sys

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_mcp_adapters.client import MultiServerMCPClient
from use_cases import MCP_URL, pick, system_prompt


async def main() -> None:
    use_case = pick(sys.argv)
    client = MultiServerMCPClient(
        {
            "delta": {
                "transport": "streamable_http",
                "url": os.environ.get("OFFNADIR_DELTA_MCP_URL", MCP_URL),
                "headers": {"Authorization": f"Bearer {os.environ['OFFNADIR_DELTA_API_KEY']}"},
            }
        }
    )
    # Give the agent only the tools this job needs: a shorter tool list is cheaper per turn,
    # and nothing outside the list can be called.
    tools = [t for t in await client.get_tools() if t.name in use_case.tools]
    model = init_chat_model(os.environ.get("MODEL", "anthropic:claude-sonnet-5-5"))
    agent = create_agent(model, tools, system_prompt=system_prompt())

    # recursion_limit caps the steps (each tool call is two), so a confused run stops.
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": use_case.prompt}]},
        {"recursion_limit": 24},
    )
    tokens_in = tokens_out = 0
    for message in result["messages"]:
        for call in getattr(message, "tool_calls", None) or []:
            print(f"-> {call['name']}({call['args']})")
        usage = getattr(message, "usage_metadata", None) or {}
        tokens_in += usage.get("input_tokens", 0)
        tokens_out += usage.get("output_tokens", 0)
    print("\n" + result["messages"][-1].text)
    print(f"\nModel tokens of this run: {tokens_in} in, {tokens_out} out")


if __name__ == "__main__":
    asyncio.run(main())
