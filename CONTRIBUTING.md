# Contributing to AgentGraph Compiler

Thank you for your interest in contributing to AgentGraph Compiler! This guide will help you get up and running quickly.

---

## Table of Contents

- [Development Setup](#development-setup)
- [Project Structure](#project-structure)
- [Adding New Edge Types](#adding-new-edge-types)
- [Adding New Node Types](#adding-new-node-types)
- [Running Tests](#running-tests)
- [Coding Standards](#coding-standards)
- [Pull Request Process](#pull-request-process)

---

## Development Setup

**Prerequisites**: Python 3.10+

**To use AgentGraph Compiler in your project** (no clone needed):
```bash
pip install agentgraph-compiler
```

**To contribute / develop AgentGraph Compiler itself:**

```bash
# Clone the repo
git clone https://github.com/cvaws/agentgraph-compiler.git
cd agentgraph-compiler

# Install all dependencies (including dev extras)
uv sync --all-extras

# Verify everything works
uv run pytest
```

---

## Project Structure

```text
src/compiler/
├── core.py          # Main compilation orchestrator — start here
├── schema.py        # Pydantic validation schemas for YAML specs
├── state.py         # TypedDict / Pydantic state schema generator
├── nodes.py         # Node function scaffold generator
├── supervisor.py    # Supervisor node scaffold generator
├── edges.py         # graph.py assembler (handles all edge types)
├── chains.py        # LLM chain scaffold generator
├── tools.py         # Tool function scaffold generator
├── documenter.py    # Mermaid flowchart generator
├── entrypoint.py    # CLI subcommands (forge compile / validate / init / ingest)
├── utils.py         # YAML parsing, path helpers, module path resolver
├── memory.py        # Checkpointer helpers (sqlite / in_memory)
├── visualize.py     # Graphviz PNG rendering utilities
└── templates/
    ├── supervisor.prompt
    └── retriever.prompt

configs/
├── config.yaml                        # Global defaults (models, vector store, embedding)
└── agents/
    ├── agent.yaml                     # Top-level multi-agent spec
    ├── sub-agents/                    # Reusable sub-agent YAMLs
    │   ├── adaptive-rag.yaml
    │   └── code-agent.yaml
    └── examples/                      # Ready-to-compile example configs
        ├── simple_rag/
        │   └── agent.yaml
        └── multi_agent/
            ├── agent.yaml
            └── sub-agents/

examples/
└── README.md                          # Instructions pointing to configs/agents/examples/

tests/
└── test_compiler.py                   # Compiler unit tests
```

---

## Adding New Edge Types

Edge types are handled in two places:

1. **`schema.py`** — Add any new fields to `EdgeConfig`.
2. **`edges.py`** — Add a new `elif edge_type == "your_type":` branch inside `generate_graph_orchestration`.

Example skeleton:

```python
elif edge_type == "your_type":
    # generate the workflow.add_edge / workflow.add_conditional_edges call
    lines.append("workflow.add_edge(...)")
```

3. **`tests/test_compiler.py`** — Add a test YAML and assertion for the new edge type.

---

## Adding New Node Types

Node type dispatch happens in `nodes.py::generate_node_placeholder`.

1. Add a new `if node_info.get("type") == "your_type":` branch to delegate to a dedicated generator.
2. Create `src/compiler/your_type.py` with the scaffold generator function.
3. Add the new `type` literal to `NodeConfig` in `schema.py` if you want strict validation.

---

## Running Tests

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run a specific test
uv run pytest tests/test_compiler.py::test_compile_graph_with_global_config
```

---

## Coding Standards

- **Formatter**: `black` — run `uv run black src/ tests/`
- **Import sorter**: `isort` — run `uv run isort src/ tests/`
- **Type hints**: All public functions must have type annotations.
- **Docstrings**: All public functions must have a docstring.
- **Generated code**: Generated scaffold files must always be valid Python. Test with `python -c "import ast; ast.parse(open('file.py').read())"`.

---

## Pull Request Process

1. **Fork** the repository and create a feature branch: `git checkout -b feat/my-feature`
2. **Implement** your change and add/update tests.
3. **Run** the full test suite: `uv run pytest`
4. **Format** your code: `uv run black src/ tests/ && uv run isort src/ tests/`
5. **Open a PR** with a clear description of what changed and why.
6. Reference any related issues using `Fixes #123`.

---

## Reporting Bugs

Please open an issue on GitHub with:
- AgentGraph Compiler version (`uv run forge --version` or check `pyproject.toml`)
- Python version
- Your agent YAML spec (redact any secrets)
- The full error traceback
