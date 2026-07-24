# AgentGraph Compiler — TODO

> Living document tracking outstanding work, bugs, and future features.
> Priority: 🔴 Critical → 🟡 Important → 🟢 Nice to have

---

## 🔴 Critical — Blocks real usage

All critical issues resolved. ✅

---

## 🟡 Important — Limits value

All important items resolved. ✅

---

## 🟢 Nice to have — Polish (v0.3.0 Roadmap)

- [ ] **`interrupt_after` support**
  - Mirror of `interrupt_before` — pause graph after a node completes rather than before it starts

- [ ] **Custom state reducers**
  - Declare arbitrary reducer functions in YAML (e.g. `operator.add` for `List[str]` accumulation, custom dedup functions)
  - Currently only `add_messages` is auto-wired for `List[BaseMessage]` fields

- [ ] **`astream()` entrypoint generation**
  - When a graph contains any `async_fn: true` nodes, generated `main.py` should use `async def main()` + `app.astream()` wrapped in `asyncio.run()`

- [ ] **Stream mode configuration**
  - Expose `stream_mode: values | updates | debug | messages` as a graph config option
  - Generated `main.py` passes it to `app.stream()`

- [ ] **`Command` primitive support**
  - Nodes that return `Command(goto=..., update={...})` for dynamic in-node routing (LangGraph ≥ 0.2)
  - No conditional edge needed — node controls its own next step

- [ ] **`get_state` / `get_state_history` helpers**
  - Generate a utility script for inspecting, replaying, and diffing thread state history

- [ ] **`forge migrate` command**
  - Detect state schema drift when YAML fields change after a previous compile
  - Offer guided migration instead of silent overwrite

- [ ] **`MessagesState` shorthand support**
  - When `state_fields` only contains `messages: List[BaseMessage]`, use built-in `MessagesState` instead of a custom TypedDict

- [ ] **`pydantic` field defaults documentation**
  - Add a warning comment in generated `state.py` for Pydantic mode noting `List[BaseMessage]` is not JSON-serialisable by default

- [ ] **`docker-compose.yaml` example**
  - Agent + Qdrant + Redis sidecar side-by-side

- [ ] **Ruff linting config**
  - Add `[tool.ruff]` section to `pyproject.toml`

---

## ✅ Completed

### v0.2.0 — Release Hardening (July 2026)

- [x] **`pyproject.toml`** — Fixed description, `requires-python ≥ 3.10`, added `langchain-anthropic` and `langchain-groq` deps, bumped version to `0.2.0`, added classifiers and PyPI metadata
- [x] **`get_module_path()` slash bug** — Converts `source_dir` filesystem separators to dotted Python module notation; fixes `ImportError` for nested sub-agents
- [x] **Broken `compiler/graph.py`** — Replaced invalid `set_entry_point("START")` runtime with a proper `load_compiled_app(source_dir)` dynamic loader
- [x] **TypedDict state generation** — `state_type: typeddict` (new default) generates LangGraph-native `TypedDict`; `state_type: pydantic` retains Pydantic `BaseModel`
- [x] **Async node scaffold** — `async_fn: true` generates `async def node_fn(state)` with async notes
- [x] **`Send` API fan-out** — `type: fan_out` edge with `target`, `field`, `key`; generates `from langgraph.types import Send` + dispatch function; compile-time validation
- [x] **Supervisor `route_field`** — Configurable routing field (default: `next`); compile-time `ValueError` if field missing from `state_fields`; routing lambda compatible with TypedDict and Pydantic
- [x] **Test coverage** — Test count 6 → 15; new tests for TypedDict, Pydantic, async, `fan_out`, supervisor_route validation, `get_module_path`, parent-scoped output, `route_field`
- [x] **`CONTRIBUTING.md`** — Dev setup, project structure, add edge/node types guide, coding standards, PR process
- [x] **`CHANGELOG.md`** — Full v0.1.0 and v0.2.0 history
- [x] **`.gitignore`** — Added `__pycache__/`, `*.egg-info`, `dist/`, `build/`, `.DS_Store`, `.vscode/`, `.mypy_cache/`, `.ruff_cache/`
- [x] **`configs/agents/examples/`** — 6 fully commented example configs covering every supported pattern:
  - `simple_rag/` — conditional edges, TypedDict state, router functions
  - `multi_agent/` — supervisor routing, `graphRef`, SQLite checkpointing
  - `react_agent/` — `tool_loop`, MCP tool stub, `add_messages`
  - `parallel_fanout/` — `fan_out` Send API, coordinator → workers → aggregator
  - `human_in_loop/` — `interrupt_before`, approve/revise loop, resume flow
  - `async_agent/` — `async_fn: true`, mixed sync+async, Anthropic provider
- [x] **`README.md`** — Fully rewritten and up-to-date with all v0.2.0 features, YAML reference for all 6 edge types, generated output structure, example table

### v0.1.0 — Initial Release

- [x] LangSmith tracing configuration in `.env.example`
- [x] `add_messages` reducer (`Annotated[List[BaseMessage], add_messages]`) in `state.py`
- [x] Streaming scaffold (`app.stream`) in generated `main.py`
- [x] Parent-scoped `source_dir` output for sub-agents
- [x] `version: "1.0"` optional field in `schema.py`
- [x] `forge compile --dry-run` flag
- [x] Multi-model LLM provider config (`provider: openai | anthropic | ollama | groq`)
- [x] Mermaid flowchart with supervisor styling and nested subgraph rendering
- [x] CLI subcommands: `forge compile`, `forge validate`, `forge init`, `forge ingest`
- [x] Tool loop scaffolding and `graphs/tools/__init__.py` export
- [x] MCP tool client stub (`source: mcp`)
- [x] Human review node stub for `interrupt_before: true` edges
- [x] Smart state preservation (skip regeneration if fields unchanged)
- [x] `configs/agents/sub-agents/` — sub-agent YAML layout
- [x] Supervisor node import fix in generated `graph.py`
- [x] YAML Pydantic schema pre-validation (`schema.py`) — edge target checks
- [x] Sub-agent state schema compatibility check
- [x] `graphRef` path resolution relative to parent YAML directory
- [x] Global config resolution from `configs/config.yaml`
- [x] Unit test suite (`tests/test_compiler.py`)
- [x] Modular compiler package (`core`, `nodes`, `edges`, `chains`, `tools`, `state`, `graph`, `entrypoint`, `documenter`, `memory`, `visualize`)
- [x] `type: supervisor` node → LLM routing scaffold
- [x] `type: supervisor_route` edge → conditional routing
- [x] `type: tool_loop` edge → `ToolNode` + loopback
- [x] `type: conditional` edge → router placeholder
- [x] `interrupt_before` flag → `workflow.compile(interrupt_before=[...])`
- [x] `memory.type: sqlite | in_memory` checkpointing
- [x] LLM binding comments in chain scaffolds
- [x] Prompt templates (`templates/supervisor.prompt`, `templates/retriever.prompt`)
- [x] Graphviz visualization utilities (`visualize.py`)
- [x] Docker + GitHub Actions CI scaffold
