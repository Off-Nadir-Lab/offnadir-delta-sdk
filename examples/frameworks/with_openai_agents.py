"""OpenAI Agents SDK agent that uses the Off-Nadir Delta MCP server for one of the five jobs.

Install:  pip install openai-agents
Run:      export OFFNADIR_DELTA_API_KEY=ond_... OPENAI_API_KEY=...
          python with_openai_agents.py disaster-collection

Without MODEL the SDK's default OpenAI model is used. For another provider, install
openai-agents[litellm] and set MODEL to a LiteLLM name, e.g. litellm/anthropic/claude-sonnet-5-5.
"""

import asyncio
import os
import sys

from agents import Agent, Runner
from agents.mcp import MCPServerStreamableHttp, create_static_tool_filter
from use_cases import MCP_URL, pick, system_prompt


async def main() -> None:
    use_case = pick(sys.argv)
    async with MCPServerStreamableHttp(
        name="Off-Nadir Delta",
        params={
            "url": os.environ.get("OFFNADIR_DELTA_MCP_URL", MCP_URL),
            "headers": {"Authorization": f"Bearer {os.environ['OFFNADIR_DELTA_API_KEY']}"},
            "timeout": 60,
        },
        cache_tools_list=True,
        # Only the tools this job needs; nothing outside the list can be called.
        tool_filter=create_static_tool_filter(allowed_tool_names=use_case.tools),
        # Some tools take longer than the SDK's 5-second default to answer.
        client_session_timeout_seconds=60,
    ) as delta:
        agent = Agent(
            name="Delta analyst",
            instructions=system_prompt(),
            mcp_servers=[delta],
            model=os.environ.get("MODEL"),  # None: the SDK's default model
        )
        # max_turns caps the model calls, so a confused run stops.
        result = await Runner.run(agent, use_case.prompt, max_turns=12)
        for item in result.new_items:
            if item.type == "tool_call_item":
                raw = item.raw_item
                print(f"-> {getattr(raw, 'name', '?')}({getattr(raw, 'arguments', '')})")
        print("\n" + str(result.final_output))
        usage = result.context_wrapper.usage
        print(f"\nModel tokens of this run: {usage.input_tokens} in, {usage.output_tokens} out")


if __name__ == "__main__":
    asyncio.run(main())
