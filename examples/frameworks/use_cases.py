"""Five jobs an agent can do with the Off-Nadir Delta MCP server, shared by every framework sample.

Each job is a task prompt plus the MCP tools the agent is allowed to call for it. The lists are
read-only on purpose: none of them creates, changes or deletes anything in your account, and the
two expensive AI tools (ask_analyst, assess_signal) are left out. Add tools when you need them —
the full list is at https://offnadir-delta.com/docs/mcp.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List

MCP_URL = "https://offnadir-delta.com/api/v1/mcp"

_RULES = (
    "You answer with the Off-Nadir Delta tools only. Keep what an official body or a measurement "
    "confirmed apart from what is only reported, and say which is which. Name each event with its "
    "event id and its date. If a tool says a field is locked by the plan or was clamped, say so "
    "instead of treating the value as absent. Call get_usage once if the token balance decides "
    "what to do next. Stop after the answer; do not repeat calls you have already made."
)


def system_prompt() -> str:
    """The instructions for the agent, with the current time so it can work out date windows."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return f"The current time is {now}. {_RULES}"


@dataclass(frozen=True)
class UseCase:
    name: str
    summary: str
    prompt: str
    tools: List[str]


USE_CASES: Dict[str, UseCase] = {
    uc.name: uc
    for uc in [
        UseCase(
            name="geopolitical-risk",
            summary="A periodic risk note on conflict and security events in one country.",
            prompt=(
                "Write a short risk note on armed conflict and security events in Sudan over the "
                "last 7 days. Use query_signals with countries ['SD'], the categories "
                "armed_conflict, kinetic and military_activity and limit 20, then "
                "query_developments with bbox [21.8, 8.6, 38.6, 23.2] (Sudan) and the same "
                "categories for what changed. List the three most significant events with date, "
                "place, what happened and how sure the record is, then one line on the trend."
            ),
            tools=["get_usage", "query_signals", "query_developments", "get_event_thread"],
        ),
        UseCase(
            name="maritime-watch",
            summary="Incidents at sea, ports and warships around one strait.",
            prompt=(
                "Watch the Strait of Hormuz. Find it with search_entities, read its recent history "
                "with get_entity, then list maritime and military events reported in the last 24 "
                "hours around it with query_signals (bbox [54, 24, 58, 28]). For any event that "
                "names a warship, check get_vessel. Report what happened, where, which ships, and "
                "what is confirmed versus only reported."
            ),
            tools=[
                "get_usage",
                "search_entities",
                "get_entity",
                "query_signals",
                "get_event_thread",
                "get_vessel",
            ],
        ),
        UseCase(
            name="disaster-collection",
            summary="Collect the natural disasters of the last day, worldwide.",
            prompt=(
                "Collect natural disasters reported or measured in the last 24 hours worldwide "
                "with query_signals (categories ['natural_disaster'], limit 10). For the two with "
                "the highest GEOINT score, open get_event_thread and give what happened, where, "
                "when, the casualties if stated, and the sources behind them."
            ),
            tools=["get_usage", "query_signals", "get_event_thread"],
        ),
        UseCase(
            name="satellite-verification",
            summary="Could a satellite check this event, with which imagery, and when next?",
            prompt=(
                "Pick the most significant event of the last 24 hours that a satellite could "
                "observe (query_signals with observableFromOrbit true, limit 5). For it, call "
                "plan_event_imagery, then predict_satellite_passes over its location for the next "
                "3 days. Say which free imagery exists before and after the event, what it could "
                "and could not show, and when the place can next be imaged and by which satellite."
            ),
            tools=[
                "get_usage",
                "query_signals",
                "plan_event_imagery",
                "search_imagery",
                "predict_satellite_passes",
            ],
        ),
        UseCase(
            name="area-monitoring",
            summary="What changed in a watched area since the last run.",
            prompt=(
                "I keep watching the Black Sea and its coast (bbox [27, 40.5, 42, 47.5]). Read my "
                "Watchlist with list_watches and the unread changes with list_notifications, then "
                "query_developments over the area with since set to 48 hours ago. Report only what "
                "changed: new events, changed casualty or damage figures, and changed locations, "
                "each with its date and source. If nothing changed, say so in one line."
            ),
            tools=[
                "get_usage",
                "list_watches",
                "list_notifications",
                "query_developments",
                "get_event_thread",
            ],
        ),
    ]
}


def pick(argv: List[str]) -> UseCase:
    """The use case named on the command line (the first one when none is given)."""
    if len(argv) > 1 and argv[1] not in USE_CASES:
        raise SystemExit(f"unknown use case {argv[1]!r}; choose one of: {', '.join(USE_CASES)}")
    return USE_CASES[argv[1]] if len(argv) > 1 else next(iter(USE_CASES.values()))
