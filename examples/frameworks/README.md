# Off-Nadir Delta in agent frameworks

Agents built with LangChain, the OpenAI Agents SDK or the Claude Agent SDK can call Off-Nadir Delta
through its MCP server. Each program here connects to the server over streamable HTTP with your API
key, gives the agent only the tools one job needs, and prints the tools it called and its answer.

| File | Framework |
|---|---|
| [`with_langchain.py`](with_langchain.py) | LangChain (`create_agent` with `langchain-mcp-adapters`) |
| [`with_openai_agents.py`](with_openai_agents.py) | OpenAI Agents SDK (`MCPServerStreamableHttp`) |
| [`with_claude_agent_sdk.py`](with_claude_agent_sdk.py) | Claude Agent SDK (an `http` MCP server) |
| [`use_cases.py`](use_cases.py) | The five jobs below, shared by all three |

For no-code tools, [`n8n/`](n8n) and [`dify/`](dify) hold workflow exports of two of the jobs
(`geopolitical-risk` weekly, `disaster-collection` daily) that run on a schedule. See
[n8n and Dify](#n8n-and-dify) below.

## The five jobs

| Name | What the agent does | Tools it may call |
|---|---|---|
| `geopolitical-risk` | A risk note on conflict and security events in one country over 7 days | `query_signals`, `query_developments`, `get_event_thread` |
| `maritime-watch` | Incidents, ships and what is confirmed around the Strait of Hormuz | `search_entities`, `get_entity`, `query_signals`, `get_event_thread`, `get_vessel` |
| `disaster-collection` | The natural disasters of the last 24 hours, with sources | `query_signals`, `get_event_thread` |
| `satellite-verification` | Whether a satellite could check an event, the imagery before and after, the next pass | `query_signals`, `plan_event_imagery`, `search_imagery`, `predict_satellite_passes` |
| `area-monitoring` | What changed in a watched area since the last run | `list_watches`, `list_notifications`, `query_developments`, `get_event_thread` |

Every job may also call `get_usage` (free) to read the token balance. The lists are read-only: no
job creates, changes or deletes anything in your account, and the two AI tools that cost the most
(`ask_analyst`, `assess_signal`) are left out. Change the prompts and tool lists in `use_cases.py`
for your own country, strait or area.

## Setup

Python 3.10 or later.

```bash
export OFFNADIR_DELTA_API_KEY=ond_...   # https://offnadir-delta.com/account/api
```

Then install one framework and set its model provider's key:

| Framework | Install | Model key |
|---|---|---|
| LangChain | `pip install langchain langgraph langchain-mcp-adapters langchain-anthropic` | `ANTHROPIC_API_KEY` (or another provider, below) |
| OpenAI Agents SDK | `pip install openai-agents` | `OPENAI_API_KEY` |
| Claude Agent SDK | `pip install claude-agent-sdk` | `ANTHROPIC_API_KEY` |

Run a job by name from this folder (the first job runs when none is named):

```bash
python with_langchain.py maritime-watch
python with_openai_agents.py disaster-collection
python with_claude_agent_sdk.py satellite-verification
```

`MODEL` picks the model:

- LangChain: any `provider:model` string `init_chat_model` accepts, for example
  `anthropic:claude-sonnet-5-5`; install that provider's LangChain package.
- OpenAI Agents SDK: unset uses the SDK's default OpenAI model. For another provider, install
  `openai-agents[litellm]` and set a LiteLLM name, for example `litellm/anthropic/claude-sonnet-5-5`.
- Claude Agent SDK: a Claude model name. The SDK can also run on Amazon Bedrock or Google Vertex AI;
  see its documentation for the variables.

## Authentication

The MCP server takes the API key as a bearer token: `Authorization: Bearer ond_...`. Every
program reads it from `OFFNADIR_DELTA_API_KEY` and sends it in that header; do not print it or
write it into a file. To point at another endpoint, set `OFFNADIR_DELTA_MCP_URL`.

## Cost

A run costs two things:

- **Model tokens**, billed by your model provider. Tool results are long JSON, so most of the cost
  is input. In our test runs (December 2026, Claude Haiku 4.5) one job used about 14,000 to 200,000
  input tokens and 800 to 3,200 output tokens; every event the agent opens adds to the input.
  A larger model costs more per token.
- **Off-Nadir Delta tokens**, from your key's balance. Some tools are free (`get_usage`,
  `list_watches`, `list_notifications`, `get_vessel`); the others are metered. In the same test
  runs one job used 0 to 11 Delta tokens. A metered call checks the balance first and is refused
  without a charge when the balance cannot cover it. Prices per tool: https://offnadir-delta.com/docs/mcp

Each program caps the steps so a confused run stops: `recursion_limit` in LangChain, `max_turns`
in the two SDKs. The Claude Agent SDK program prints the run's model cost and every tool call it
refused because the job did not allow it.

## Limits

- What a tool returns follows your plan. A field the plan does not open comes back with
  `plan_lock` or a `denial` naming the plan that opens it; the system prompt in `use_cases.py`
  tells the agent to report that instead of treating the value as missing.
- The MCP tools return compact rows and a `full_records` pointer. For every field, bulk pages, or
  operations the MCP server does not carry (monitored areas, standing orders, uploads, elevation,
  ship detection), use the REST API or the Python SDK in the parent folder:
  https://offnadir-delta.com/docs/api
- An answer is only as current as the record: events are dated by their reports, and a place is
  given only as precisely as the reporting allows.

## n8n and Dify

Each file is a workflow you import, not a program. Both run a job on a schedule: an AI agent node
with a chat model and the Off-Nadir Delta MCP server, limited to the job's read-only tools, with
the same task prompt and rules as `use_cases.py`.

| File | Tool | Schedule (UTC) |
|---|---|---|
| [`n8n/geopolitical-risk.json`](n8n/geopolitical-risk.json) | n8n | Mondays 06:00 |
| [`n8n/disaster-collection.json`](n8n/disaster-collection.json) | n8n | Daily 06:00 |
| [`dify/geopolitical-risk.yml`](dify/geopolitical-risk.yml) | Dify | Mondays 06:00 |
| [`dify/disaster-collection.yml`](dify/disaster-collection.yml) | Dify | Daily 06:00 |

The files hold no keys. Both default to Anthropic's Claude Haiku 4.5; switch the model in the
chat model node (n8n) or the agent node (Dify) to use another provider.

### n8n

Tested on n8n 3.5.6, self-hosted with Docker.

1. **Workflows → Import from File**, and pick a JSON file.
2. Open the **Off-Nadir Delta MCP** node and create a **Bearer Auth** credential whose token is
   your API key (`ond_...`). The node connects to `https://offnadir-delta.com/api/v1/mcp` over
   HTTP Streamable and offers the agent only the tools listed in **Tools to Include**.
3. Open the **Chat Model** node and add an Anthropic credential, or replace the node with another
   chat model node.
4. Click **Execute workflow** (the **Run now** trigger) to try it. The answer is the `output`
   field of the **Delta agent** node. Connect a node after it (email, Slack, a sheet) to deliver it.
5. Publish (activate) the workflow to run it on the **Schedule** trigger. The schedule uses the
   instance's time zone (`GENERIC_TIMEZONE`).

The system message gives the agent the current time with `{{ $now }}`, so the job's date
window ("the last 7 days") is worked out at run time.

### Dify

Tested on Dify 1.21.0, self-hosted with Docker Compose. The workflows use the **Schedule** trigger,
the **Agent** node with the `langgenius/agent` strategy plugin (Function Calling), and MCP tools.

1. **Tools → MCP → Add MCP Server (HTTP)**:
   - Server URL: `https://offnadir-delta.com/api/v1/mcp`
   - Name: `Off-Nadir Delta`
   - Server identifier: `offnadir-delta` (the workflows find the tools by this identifier)
   - Headers: `Authorization` = `Bearer ond_...`
2. **Create App → Import DSL file**, and pick a YAML file. Dify offers to install the plugins it
   needs (the Agent strategy and the Anthropic model provider).
3. In **Settings → Model Provider**, add your Anthropic API key, or pick another model in the
   **Delta agent** node.
4. Run the workflow from the editor to try it, then **Publish** it to run on the schedule. The
   answer is the `answer` output. A **Current time** code node gives the agent the time of the
   run.

With the Function Calling strategy, the `text` the agent writes includes the short sentences it
says between tool calls ("Now let me get the details…") before the final answer.

### What the test runs used

December 2026, with Claude Haiku 4.5 on Amazon Bedrock in place of the Anthropic node (the rest of
each workflow as exported), against the live MCP server:

| Run | Tool calls that succeeded | Model tokens |
|---|---|---|
| n8n, `disaster-collection` | `query_signals`, `get_event_thread` ×2 | 129,577 in, 1,469 out |
| n8n, `geopolitical-risk` | `query_signals`, `query_developments` | 36,757 in, 899 out |
| Dify, `disaster-collection` | `query_signals`, `get_event_thread` ×2 | 78,041 (in and out) |
| Dify, `geopolitical-risk` | `query_signals`, `query_developments`, `get_event_thread` ×3 | 64,270 (in and out) |

The four runs used 71 Off-Nadir Delta tokens together. How many tokens one run uses depends on
how many events the agent opens. The agent node stops after 10 steps (`maxIterations` in n8n,
`maximum_iterations` in Dify).
