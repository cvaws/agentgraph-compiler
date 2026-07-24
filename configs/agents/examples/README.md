# AgentGraph Compiler — Example Agents

Each example is a complete, compilable agent YAML under `configs/agents/examples/`.
All examples use the same workflow: `forge compile → implement scaffolds → run`.

---

## 🗺️ Scenario Coverage

| Example | Pattern | Key Features |
|---|---|---|
| [`simple_rag/`](#simple_rag) | Single-agent RAG | `conditional` edges, TypedDict state, router functions |
| [`multi_agent/`](#multi_agent) | Supervisor + sub-agents | `supervisor_route`, `graphRef`, SQLite checkpointing |
| [`react_agent/`](#react_agent) | ReAct tool loop | `tool_loop`, MCP tool stub, `add_messages` |
| [`parallel_fanout/`](#parallel_fanout) | Parallel fan-out | `fan_out` (Send API), coordinator → workers → aggregator |
| [`human_in_loop/`](#human_in_loop) | Human-in-the-loop | `interrupt_before`, approve/revise cycle, resume flow |
| [`async_agent/`](#async_agent) | Async nodes | `async_fn: true`, mixed sync+async, `app.astream()` |

---

## Directory Structure

```text
configs/agents/examples/
├── simple_rag/
│   └── agent.yaml
├── multi_agent/
│   ├── agent.yaml
│   └── sub-agents/
│       ├── rag_agent.yaml
│       └── code_agent.yaml
├── react_agent/
│   └── agent.yaml
├── parallel_fanout/
│   └── agent.yaml
├── human_in_loop/
│   └── agent.yaml
└── async_agent/
    └── agent.yaml
```

---

## Setup

```bash
cp .env.example .env
# Fill in OPENAI_API_KEY (and optionally LANGCHAIN_API_KEY for LangSmith tracing)
```

---

<a name="simple_rag"></a>
## 1. `simple_rag` — Single-Agent Adaptive RAG

**Best starting point.** A single-agent graph that retrieves documents, grades their relevance, optionally falls back to web search, and generates a final answer.

**Demonstrates:**
- `TypedDict` state schema (LangGraph-native default)
- `conditional` edges with custom router functions
- Per-chain LLM provider config (`openai`)
- `in_memory` checkpointing

```bash
uv run forge compile configs/agents/examples/simple_rag/agent.yaml
uv run python simple_rag_agent/main.py "What is Retrieval Augmented Generation?"
```

---

<a name="multi_agent"></a>
## 2. `multi_agent` — Supervisor + 2 Sub-Agents

A supervisor node routes requests to a RAG sub-agent (for knowledge questions) or a Code sub-agent (for programming tasks). Sub-agents compile as nested directories under the parent `source_dir`.

**Demonstrates:**
- `type: supervisor` LLM routing with `route_field: next`
- `graphRef` hierarchical sub-agent compilation
- Parent-scoped output: `multi_agent/rag_agent/`, `multi_agent/code_agent/`
- `add_messages` reducer on `List[BaseMessage]` fields
- SQLite checkpointing for persistent conversation memory

```bash
uv run forge compile configs/agents/examples/multi_agent/agent.yaml
uv run python multi_agent/main.py "Explain the difference between RAG and fine-tuning"
uv run python multi_agent/main.py "Write a Python fibonacci function"
```

---

<a name="react_agent"></a>
## 3. `react_agent` — ReAct Tool Loop

A single LLM node that reasons and acts in a loop, calling tools until it has enough information to answer. Includes a standard web search tool, a calculator, and an MCP tool client stub.

**Demonstrates:**
- `type: tool_loop` edge — wires `LLM → ToolNode → LLM` automatically
- `source: mcp` MCP tool client stub (connects to an external MCP server)
- Standard LangChain tools bound to the agent chain
- `add_messages` state field tracking the full conversation

```bash
uv run forge compile configs/agents/examples/react_agent/agent.yaml
uv run python react_agent/main.py "What is the current price of Bitcoin?"
```

---

<a name="parallel_fanout"></a>
## 4. `parallel_fanout` — Parallel Fan-Out (Send API)

A coordinator node decomposes a query into subtasks and dispatches them to worker nodes **simultaneously** using LangGraph's `Send` API. An aggregator merges the parallel results.

**Demonstrates:**
- `type: fan_out` edge with `target`, `field`, `key` params
- `from langgraph.types import Send` parallel dispatch
- Coordinator → parallel workers → aggregator convergence pattern

```bash
uv run forge compile configs/agents/examples/parallel_fanout/agent.yaml
uv run python parallel_fanout/main.py "Analyse Apple, Google, and Microsoft Q3 results"
```

---

<a name="human_in_loop"></a>
## 5. `human_in_loop` — Human-in-the-Loop

The graph drafts content, **pauses** before the review node for a human to inspect and optionally edit, then either approves or requests revisions in a loop.

**Demonstrates:**
- `interrupt_before: true` on an edge — graph halts before the target node
- SQLite checkpointing (required for stateful interrupt/resume)
- Approve/revise loop using `conditional` edges
- Resume patterns: `app.invoke(None, config=thread_config)` or `app.update_state(...)`

```bash
uv run forge compile configs/agents/examples/human_in_loop/agent.yaml
uv run python human_in_loop/main.py "Draft a press release about our Q3 results"
```

> **Resuming after interrupt:**
> ```python
> thread_config = {"configurable": {"thread_id": "review-1"}}
> # Inject feedback and approve:
> app.update_state(thread_config, {"feedback": "Shorten the intro.", "approved": True})
> # Resume:
> for event in app.stream(None, config=thread_config):
>     print(event)
> ```

---

<a name="async_agent"></a>
## 6. `async_agent` — Async Nodes

An agent that mixes `async def` and standard `def` nodes. Async nodes can `await` concurrent I/O operations (HTTP, databases, async LLM calls) without blocking the event loop.

**Demonstrates:**
- `async_fn: true` on node declarations → generates `async def node_fn(state)`
- Mixing async retrieval with sync post-processing in the same graph
- Anthropic provider (`claude-3-5-haiku`) for the summarisation chain
- Use `app.astream()` in the generated `main.py` for async streaming

```bash
uv run forge compile configs/agents/examples/async_agent/agent.yaml
uv run python async_agent/main.py "Summarise the latest AI research trends"
```
