"""The agent-framework samples (examples/frameworks, OFF-1214) must at least parse and load.

They import LangChain, the OpenAI Agents SDK and the Claude Agent SDK, which this SDK does not
depend on, so they are not type-checked with the other examples. Parsing every file and loading
the shared job definitions catches a syntax slip before the files reach the public examples repo;
the tool names are checked against the served MCP tools on the application side.
"""

import ast
import importlib.util
from pathlib import Path

FRAMEWORKS = Path(__file__).resolve().parent.parent / "examples" / "frameworks"


def test_framework_samples_parse() -> None:
    files = sorted(FRAMEWORKS.glob("*.py"))
    assert len(files) >= 4, files
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        assert ast.get_docstring(tree), f"{path.name} has no module docstring"


def test_use_cases_load() -> None:
    spec = importlib.util.spec_from_file_location("use_cases", FRAMEWORKS / "use_cases.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert len(module.USE_CASES) == 5
    for case in module.USE_CASES.values():
        assert "get_usage" in case.tools
    assert "The current time is" in module.system_prompt()
    assert module.pick(["x"]).name == "geopolitical-risk"
