# Changelog

All notable changes to GraphForge are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

## [0.2.5] — 2026-07-24

### Changed
- Rebranded project title, documentation, CLI output, module docstrings, and prompt templates from `GraphForge` to `AgentGraph Compiler`.

---

## [0.2.4] — 2026-07-24

### Fixed
- Updated PyPI and repository documentation links to point directly to the live GitHub Wiki page.

---

## [0.2.3] — 2026-07-24

### Fixed
- Converted all relative document links in `README.md` to absolute GitHub URLs so they render properly on PyPI project pages.

---

## [0.2.2] — 2026-07-24

### Fixed
- Updated repository and documentation URLs to `https://github.com/cvaws/agentgraph-compiler`.

---

## [0.2.1] — 2026-07-24

### Fixed
- Updated package repository, documentation, homepage, and bug tracker links to point to official repository: `https://github.com/cvaws/GraphForge`.

---

## [0.2.0] — 2026-07-23

### Added
- **TypedDict state generation** — `state_type: typeddict` (new default) generates LangGraph-native `TypedDict` classes with `Annotated[..., add_messages]` reducers. `state_type: pydantic` retains the legacy Pydantic path.
- **`Send` API fan-out edges** — New `type: fan_out` edge type generates parallel dispatch via `langgraph.types.Send`, enabling one supervisor node to dispatch the same worker node to multiple inputs simultaneously.
- **Async node scaffolding** — `async_fn: true` on any node declaration generates `async def node_fn(state)` with notes on awaiting LLM/tool calls.
- **Configurable supervisor route field** — `route_field: next` on supervisor node declarations makes the routing field name configurable (previously hardcoded to `next`).
- **Schema validation for `supervisor_route`** — Compile-time error if the `route_field` is not declared in `state_fields`.
- **Schema validation for `fan_out`** — Compile-time error if `target` or `field` are missing.
- **Parent-scoped sub-agent output** — Sub-agent code is now generated inside subdirectories under the parent agent's `source_dir` (e.g. `my_agent/adaptive_rag/`).
- **`forge compile --dry-run`** — Preview validation without writing files.
- **`forge validate`**, **`forge init`**, **`forge ingest`** CLI subcommands.
- **Multi-model LLM providers** — `provider: openai | anthropic | ollama | groq` per chain or supervisor node, with model-specific LangChain imports scaffolded.
- **`add_messages` reducer** — `List[BaseMessage]` fields in state schemas use `Annotated[List[BaseMessage], add_messages]` automatically.
- **Real-time streaming in `main.py`** — Generated entrypoints use `app.stream()` with thread config for node-by-node event output.
- **Mermaid flowchart improvements** — Word-boundary text wrapping, distinct gold supervisor node style, nested subgraph rendering.
- **YAML schema versioning** — Optional `version: "1.0"` field in agent YAML.
- **MCP tool client scaffolding** — `source: mcp` in the `tools` block generates an MCP client stub.
- **Human-in-the-loop node** — `interrupt_before: true` edges scaffold a `human_review` node stub with resume instructions.
- **Smart state preservation** — Existing `state.py` is skipped unless fields have changed.
- **LangSmith tracing config** — `LANGCHAIN_TRACING_V2`, `LANGCHAIN_API_KEY`, `LANGCHAIN_PROJECT` added to `.env.example`.
- **`CONTRIBUTING.md`** — Dev setup, project structure, edge/node type extension guide.
- **`CHANGELOG.md`** (this file).

### Fixed
- `get_module_path()` now converts filesystem path separators (`/`) to Python dotted module notation, fixing `ImportError` for nested sub-agents compiled under `parent_source_dir/sub_source_dir`.
- Replaced broken `src/compiler/graph.py` runtime utility (which called the invalid `set_entry_point("START")`) with a proper dynamic app loader.
- `supervisor_route` routing lambda now works with both TypedDict (`state["next"]`) and Pydantic (`state.next`) state.
- `tool_loop` `tool_calls` detection now works with both TypedDict and Pydantic state.
- `pyproject.toml` description, `requires-python` (was `>=3.14`, now `>=3.10`), and missing `langchain-anthropic`/`langchain-groq` dependencies.

### Changed
- Default state generation mode changed from `pydantic` to `typeddict` — the LangGraph-native approach. Set `state_type: pydantic` to opt back into Pydantic.
- `.gitignore` now includes `__pycache__/`, `*.egg-info`, `dist/`, `build/`, `.DS_Store`, `.mypy_cache/`, `.ruff_cache/`.

---

## [0.1.0] — 2026-07-01

### Added
- Initial release of GraphForge compiler.
- Declarative YAML → LangGraph multi-agent scaffolding.
- `type: supervisor` node generating LLM routing scaffold.
- `type: supervisor_route`, `standard`, `conditional`, `tool_loop` edge types.
- Pydantic `BaseModel` state generation.
- Checkpointing (`memory.type: sqlite | in_memory`).
- Mermaid flowchart generation (`flowchart.md`).
- `graphRef` recursive sub-agent compilation.
- Prompt template system (`templates/*.prompt`).
- Graphviz visualization utilities.
- Docker + GitHub Actions CI scaffold.
