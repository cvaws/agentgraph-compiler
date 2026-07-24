import os
import shutil
import pytest
from pathlib import Path
from compiler.utils import load_global_config, parse_config
from compiler.core import compile_graph

@pytest.fixture
def temp_workspace(tmp_path):
    orig_cwd = os.getcwd()
    os.chdir(tmp_path)
    
    # Create configs directory
    configs_dir = tmp_path / "configs"
    configs_dir.mkdir(parents=True, exist_ok=True)
    
    config_yaml = configs_dir / "config.yaml"
    config_yaml.write_text("""
models:
  chat:
    name: gemma4:26b
    temperature: 0.5
  embedding:
    name: embeddinggemma:latest
    provider: ollama
    dimensions: 768

vector_store:
  name: qdrant
  url: "http://localhost:6333"
  collection: "agent"
""", encoding="utf-8")

    agents_dir = configs_dir / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    sub_agents_dir = agents_dir / "sub-agents"
    sub_agents_dir.mkdir(parents=True, exist_ok=True)

    sub_agent_yaml = sub_agents_dir / "sub_agent.yaml"
    sub_agent_yaml.write_text("""
graph:
  source_dir: "sub_target"
  state_schema: "graphs.state.SubState"
  state_fields:
    task: "str"

nodes:
  process:
    module: "graphs.nodes.process"
    function: "process"
    chains: ["sub_chain"]

chains:
  sub_chain:
    module: "graphs.chains.sub_chain"
    runnable: "sub_chain"

edges:
  - type: standard
    start: START
    end: process
  - type: standard
    start: process
    end: END
""", encoding="utf-8")

    main_agent_yaml = agents_dir / "agent.yaml"
    main_agent_yaml.write_text("""
graph:
  source_dir: "main_target"
  state_schema: "graphs.state.MainState"
  state_fields:
    messages: "List[BaseMessage]"
    next: "str"

nodes:
  supervisor:
    type: supervisor
    routes_to: [sub_agent]

  sub_agent:
    graphRef: "sub-agents/sub_agent.yaml"

edges:
  - type: standard
    start: START
    end: supervisor
  - type: supervisor_route
    start: supervisor
    routes_to: [sub_agent]
    end: END
""", encoding="utf-8")

    yield tmp_path
    os.chdir(orig_cwd)


def test_load_global_config(temp_workspace):
    conf = load_global_config("configs/config.yaml")
    assert conf["models"]["chat"]["name"] == "gemma4:26b"
    assert conf["vector_store"]["name"] == "qdrant"


def test_compile_graph_with_global_config(temp_workspace):
    main_yaml = temp_workspace / "configs" / "agents" / "agent.yaml"
    config = compile_graph(str(main_yaml))
    
    assert (temp_workspace / "main_target" / "graphs" / "graph.py").exists()
    assert (temp_workspace / "main_target" / "sub_target" / "graphs" / "graph.py").exists()

    supervisor_file = temp_workspace / "main_target" / "graphs" / "nodes" / "supervisor.py"
    assert supervisor_file.exists()



def test_invalid_edge_target_validation(temp_workspace):
    invalid_yaml = temp_workspace / "invalid_agent.yaml"
    invalid_yaml.write_text("""
graph:
  source_dir: "invalid_target"
nodes:
  node_a:
    module: "graphs.nodes.a"
edges:
  - type: standard
    start: START
    end: nonexistent_node
""", encoding="utf-8")

    with pytest.raises(ValueError, match="end node 'nonexistent_node' is not defined"):
        compile_graph(str(invalid_yaml))


def test_tool_loop_and_mcp_scaffolding(temp_workspace):
    mcp_yaml = temp_workspace / "mcp_agent.yaml"
    mcp_yaml.write_text("""
graph:
  source_dir: "mcp_target"
nodes:
  agent_node:
    module: "graphs.nodes.agent_node"
tools:
  mcp_tool:
    source: mcp
    server_url: "http://localhost:8000/mcp"
edges:
  - type: tool_loop
    start: agent_node
    tool_node: tools
    end: END
""", encoding="utf-8")

    compile_graph(str(mcp_yaml))
    
    tools_init = temp_workspace / "mcp_target" / "graphs" / "tools" / "__init__.py"
    assert tools_init.exists()
    assert "tools = [mcp_tool]" in tools_init.read_text()


    mcp_file = temp_workspace / "mcp_target" / "graphs" / "tools" / "mcp_tool.py"
    assert mcp_file.exists()
    assert "MCP Tool Client scaffold" in mcp_file.read_text()


def test_dry_run_flag(temp_workspace):
    dry_yaml = temp_workspace / "dry_agent.yaml"
    dry_yaml.write_text("""
version: "1.0"
graph:
  source_dir: "dry_target"
nodes:
  node_a:
    module: "graphs.nodes.a"
edges:
  - type: standard
    start: START
    end: node_a
""", encoding="utf-8")

    compile_graph(str(dry_yaml), dry_run=True)
    assert not (temp_workspace / "dry_target").exists()


def test_multi_provider_llm_scaffolding(temp_workspace):
    multi_yaml = temp_workspace / "multi_llm.yaml"
    multi_yaml.write_text("""
version: "1.0"
graph:
  source_dir: "multi_target"
  state_fields:
    messages: "List[BaseMessage]"
    next: "str"
nodes:
  supervisor:
    type: supervisor
    provider: anthropic
    llm: claude-3-5-sonnet-20241022
    routes_to: [worker]
  worker:
    module: "graphs.nodes.worker"
    chains: ["anthropic_chain"]
chains:
  anthropic_chain:
    module: "graphs.chains.anthropic_chain"
    provider: anthropic
    llm: claude-3-5-sonnet-20241022
edges:
  - type: standard
    start: START
    end: supervisor
  - type: supervisor_route
    start: supervisor
    routes_to: [worker]
    end: END
""", encoding="utf-8")


    compile_graph(str(multi_yaml))

    chain_file = temp_workspace / "multi_target" / "graphs" / "chains" / "anthropic_chain.py"
    assert chain_file.exists()
    assert "from langchain_anthropic import ChatAnthropic" in chain_file.read_text()

    sup_file = temp_workspace / "multi_target" / "graphs" / "nodes" / "supervisor.py"
    assert sup_file.exists()
    assert "from langchain_anthropic import ChatAnthropic" in sup_file.read_text()

    state_file = temp_workspace / "multi_target" / "graphs" / "state.py"
    assert state_file.exists()
    assert "from langgraph.graph.message import add_messages" in state_file.read_text()
    assert "Annotated[List[BaseMessage], add_messages]" in state_file.read_text()


def test_typeddict_state_generation(temp_workspace):
    """TypedDict state generation should produce a TypedDict class (not BaseModel)."""
    yaml_file = temp_workspace / "td_agent.yaml"
    yaml_file.write_text("""
version: "1.0"
graph:
  source_dir: "td_target"
  state_type: typeddict
  state_schema: "graphs.state.AgentState"
  state_fields:
    messages: "List[BaseMessage]"
    question: "str"
nodes:
  node_a:
    module: "graphs.nodes.a"
edges:
  - type: standard
    start: START
    end: node_a
""", encoding="utf-8")

    compile_graph(str(yaml_file))

    state_file = temp_workspace / "td_target" / "graphs" / "state.py"
    content = state_file.read_text()
    assert "class AgentState(TypedDict):" in content
    assert "BaseModel" not in content
    assert "Annotated[List[BaseMessage], add_messages]" in content
    assert "from langgraph.graph.message import add_messages" in content


def test_pydantic_state_generation(temp_workspace):
    """Pydantic state generation should produce a BaseModel class."""
    yaml_file = temp_workspace / "pyd_agent.yaml"
    yaml_file.write_text("""
version: "1.0"
graph:
  source_dir: "pyd_target"
  state_type: pydantic
  state_schema: "graphs.state.AgentState"
  state_fields:
    question: "str"
    generation: "str"
nodes:
  node_a:
    module: "graphs.nodes.a"
edges:
  - type: standard
    start: START
    end: node_a
""", encoding="utf-8")

    compile_graph(str(yaml_file))

    state_file = temp_workspace / "pyd_target" / "graphs" / "state.py"
    content = state_file.read_text()
    assert "class AgentState(BaseModel):" in content
    assert "TypedDict" not in content


def test_async_node_scaffolding(temp_workspace):
    """Async nodes scaffold `async def` function signatures."""
    yaml_file = temp_workspace / "async_agent.yaml"
    yaml_file.write_text("""
version: "1.0"
graph:
  source_dir: "async_target"
  state_fields:
    question: "str"
nodes:
  async_worker:
    module: "graphs.nodes.async_worker"
    function: "async_worker"
    async_fn: true
    description: "Async LLM call node."
edges:
  - type: standard
    start: START
    end: async_worker
""", encoding="utf-8")

    compile_graph(str(yaml_file))

    node_file = temp_workspace / "async_target" / "graphs" / "nodes" / "async_worker.py"
    content = node_file.read_text()
    assert "async def async_worker(" in content


def test_fan_out_edge_type(temp_workspace):
    """fan_out edges should generate Send API code in graph.py."""
    yaml_file = temp_workspace / "fanout_agent.yaml"
    yaml_file.write_text("""
version: "1.0"
graph:
  source_dir: "fanout_target"
  state_fields:
    tasks: "List[str]"
nodes:
  coordinator:
    module: "graphs.nodes.coordinator"
  worker:
    module: "graphs.nodes.worker"
  aggregator:
    module: "graphs.nodes.aggregator"
edges:
  - type: standard
    start: START
    end: coordinator
  - type: fan_out
    start: coordinator
    target: worker
    field: tasks
    key: task
    end: aggregator
  - type: standard
    start: aggregator
    end: END
""", encoding="utf-8")

    compile_graph(str(yaml_file))

    graph_file = temp_workspace / "fanout_target" / "graphs" / "graph.py"
    content = graph_file.read_text()
    assert "from langgraph.types import Send" in content
    assert "Send('worker'" in content
    assert "_fan_out_coordinator_to_worker" in content


def test_supervisor_route_validates_route_field(temp_workspace):
    """supervisor_route should raise ValueError if route_field is missing from state_fields."""
    yaml_file = temp_workspace / "missing_next.yaml"
    yaml_file.write_text("""
version: "1.0"
graph:
  source_dir: "missing_next_target"
  state_fields:
    question: "str"
nodes:
  supervisor:
    type: supervisor
    routes_to: [worker]
  worker:
    module: "graphs.nodes.worker"
edges:
  - type: standard
    start: START
    end: supervisor
  - type: supervisor_route
    start: supervisor
    routes_to: [worker]
    end: END
""", encoding="utf-8")

    import pytest
    with pytest.raises(ValueError, match="requires 'next' in state_fields"):
        compile_graph(str(yaml_file))


def test_fan_out_validation_requires_target(temp_workspace):
    """fan_out edge without 'target' should fail validation."""
    yaml_file = temp_workspace / "invalid_fanout.yaml"
    yaml_file.write_text("""
version: "1.0"
graph:
  source_dir: "invalid_fanout_target"
  state_fields:
    tasks: "List[str]"
nodes:
  coordinator:
    module: "graphs.nodes.coordinator"
edges:
  - type: fan_out
    start: coordinator
    field: tasks
""", encoding="utf-8")

    import pytest
    with pytest.raises(ValueError, match="fan_out requires a 'target'"):
        compile_graph(str(yaml_file))


def test_get_module_path_nested_source_dir():
    """get_module_path should convert path separators to dotted notation."""
    from compiler.utils import get_module_path
    result = get_module_path("my_agent/adaptive_rag", "graphs.state")
    assert result == "my_agent.adaptive_rag.graphs.state"
    assert "/" not in result

    # Non-local module should pass through unchanged
    result = get_module_path("my_agent", "langchain_core.messages")
    assert result == "langchain_core.messages"


def test_parent_scoped_sub_agent_output(temp_workspace):
    """Sub-agent code should be generated inside parent source_dir/sub source_dir."""
    main_yaml = temp_workspace / "configs" / "agents" / "agent.yaml"
    compile_graph(str(main_yaml))

    # Sub-agent output should be under main_target/, NOT at root
    assert (temp_workspace / "main_target" / "sub_target" / "graphs" / "graph.py").exists()
    assert not (temp_workspace / "sub_target").exists()


def test_supervisor_route_field_configurable(temp_workspace):
    """supervisor_route should use the configured route_field, not hardcoded 'next'."""
    yaml_file = temp_workspace / "custom_route.yaml"
    yaml_file.write_text("""
version: "1.0"
graph:
  source_dir: "custom_route_target"
  state_fields:
    decision: "str"
    question: "str"
nodes:
  supervisor:
    type: supervisor
    route_field: decision
    routes_to: [worker]
  worker:
    module: "graphs.nodes.worker"
edges:
  - type: standard
    start: START
    end: supervisor
  - type: supervisor_route
    start: supervisor
    routes_to: [worker]
    end: END
""", encoding="utf-8")

    compile_graph(str(yaml_file))

    graph_file = temp_workspace / "custom_route_target" / "graphs" / "graph.py"
    content = graph_file.read_text()
    assert "state['decision']" in content
    assert "state['next']" not in content





