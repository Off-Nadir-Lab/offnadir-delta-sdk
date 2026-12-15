"""Claude Agent SDK agent that uses the Off-Nadir Delta MCP server for one of the five jobs.

Install:  pip install claude-agent-sdk
Run:      export OFFNADIR_DELTA_API_KEY=ond_... ANTHROPIC_API_KEY=...
          python with_claude_agent_sdk.py satellite-verification

MODEL picks the Claude model (default: the SDK's own). The SDK also runs on Amazon Bedrock or
Google Vertex AI when the variables in its documentation are set instead of ANTHROPIC_API_KEY.
"""

import asyncio
import os
import sys

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    ToolUseBlock,
    query,
)
from use_cases import MCP_URL, pick, system_prompt


async def main() -> None:
    use_case = pick(sys.argv)
    options = ClaudeAgentOptions(
        system_prompt=system_prompt(),
        mcp_servers={
            "delta": {
                "type": "http",
                "url": os.environ.get("OFFNADIR_DELTA_MCP_URL", MCP_URL),
                "headers": {"Authorization": f"Bearer {os.environ['OFFNADIR_DELTA_API_KEY']}"},
            }
        },
        # MCP tools are named mcp__<server>__<tool>. Allow only this job's tools and deny the
        # rest without asking (dontAsk). No built-in tool (files, shell, web): Delta alone.
        tools=[],
        allowed_tools=[f"mcp__delta__{t}" for t in use_case.tools],
        permission_mode="dontAsk",
        strict_mcp_config=True,
        setting_sources=[],
        max_turns=12,
        model=os.environ.get("MODEL"),
    )
    async for message in query(prompt=use_case.prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"-> {block.name.removeprefix('mcp__delta__')}({block.input})")
        elif isinstance(message, ResultMessage):
            print("\n" + (message.result or ""))
            for denial in message.permission_denials or []:
                print(f"Denied (not in this job's tools): {denial.get('tool_name')}")
            if message.total_cost_usd is not None:
                print(f"\nModel cost of this run: ${message.total_cost_usd:.4f}")


if __name__ == "__main__":
    asyncio.run(main())
