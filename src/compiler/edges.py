from pathlib import Path
from .utils import get_module_path


def generate_router_placeholder(source_dir: str, edge: dict, state_class: str) -> None:
    """Creates a placeholder file for the conditional router if it doesn't exist."""
    router_info = edge.get("router", {})
    module_str = router_info.get("module", "")
    func_name = router_info.get("function")

    if not module_str or not func_name:
        return

    parts = module_str.split(".")
    file_path = Path(source_dir) / f"{'/'.join(parts)}.py"
    file_path.parent.mkdir(parents=True, exist_ok=True)

    # Touch __init__.py at parent levels
    for i in range(1, len(parts)):
        parent_init = Path(source_dir) / f"{'/'.join(parts[:i])}" / "__init__.py"
        if not parent_init.exists():
            parent_init.touch()

    if file_path.exists():
        with open(file_path, "r") as f:
            existing_content = f.read()
        if f"def {func_name}(" in existing_content:
            print(f"Router function '{func_name}' already exists in module {module_str}. Skipping.")
            return

        # Append only the new function definition
        mappings = edge.get("mappings", {})
        keys = list(mappings.keys())
        func_content = f'''

def {func_name}(state: {state_class}) -> str:
    """
    Conditional edge router. Return one of: {keys}
    """
    print("---RUNNING ROUTER: {func_name}---")

    # TODO: implement routing logic
    # Example: return "websearch" if state.web_search else "generate"
    return "{keys[0] if keys else 'end'}"
'''
        with open(file_path, "a") as f:
            f.write(func_content)
        print(f"Appended router function '{func_name}' to existing module: {file_path}")
        return

    state_module = get_module_path(source_dir, "graphs.state")
    mappings = edge.get("mappings", {})
    keys = list(mappings.keys())
    content = f'''from {state_module} import {state_class}


def {func_name}(state: {state_class}) -> str:
    """
    Conditional edge router. Return one of: {keys}
    """
    print("---RUNNING ROUTER: {func_name}---")

    # TODO: implement routing logic
    # Example: return "websearch" if state.web_search else "generate"
    return "{keys[0] if keys else 'end'}"
'''
    with open(file_path, "w") as f:
        f.write(content)
    print(f"Scaffolded router placeholder at: {file_path}")


def generate_graph_orchestration(
    source_dir: str,
    state_schema: str,
    nodes: dict,
    edges: list,
    subgraphs: dict = None,
    memory_config: dict = None,
) -> None:
    """Compiles and generates/overwrites graphs/graph.py.

    Handles:
    - standard edges
    - conditional edges
    - supervisor_route edges (conditional from supervisor via 'next' state field)
    - tool_loop edges (ToolNode + conditional back to LLM)
    - interrupt_before flags
    - checkpointer wiring based on memory_config
    """
    if subgraphs is None:
        subgraphs = {}
    if memory_config is None:
        memory_config = {}

    graph_file = Path(source_dir) / "graphs" / "graph.py"
    state_class = state_schema.split(".")[-1]

    lines = [
        "# Auto-generated LangGraph workflow definition",
        "from langgraph.graph import StateGraph, START, END",
        f"from {get_module_path(source_dir, 'graphs.state')} import {state_class}",
    ]

    # Check for tool_loop edges — need ToolNode
    has_tool_loop = any(e.get("type") == "tool_loop" for e in edges)
    if has_tool_loop:
        lines.append("from langgraph.prebuilt import ToolNode")

    # Check for fan_out edges — need Send
    has_fan_out = any(e.get("type") == "fan_out" for e in edges)
    if has_fan_out:
        lines.append("from langgraph.types import Send")

    # Memory / checkpointer import
    memory_type = memory_config.get("type", "")
    if memory_type == "sqlite":
        db_path = memory_config.get("db_path", ".checkpoints/agent.db")
        lines.append("from langgraph.checkpoint.sqlite import SqliteSaver")
        lines.append("import os")
        lines.append(f'_DB_PATH = "{db_path}"')
        lines.append("os.makedirs(os.path.dirname(_DB_PATH) or '.', exist_ok=True)")
        lines.append("_checkpointer = SqliteSaver.from_conn_string(_DB_PATH)")
    elif memory_type == "in_memory":
        lines.append("from langgraph.checkpoint.memory import MemorySaver")
        lines.append("_checkpointer = MemorySaver()")
    else:
        lines.append("# No checkpointer configured — graph runs statelessly.")
        lines.append("# To add persistence, set memory.type in your agent YAML.")
        lines.append("_checkpointer = None")

    lines.append("")

    # Import nodes
    for node_name, node_info in nodes.items():
        if "graphRef" in node_info:
            sub_config = subgraphs.get(node_name, {})
            sub_source_dir = sub_config.get("graph", {}).get("source_dir", "src")
            sub_app_import = get_module_path(source_dir, f"{sub_source_dir}.graphs.graph")
            lines.append(f"from {sub_app_import} import app as {node_name}_app")
        else:
            func = node_info.get("function", node_name)
            module_str = node_info.get("module", f"graphs.nodes.{node_name}")
            lines.append(f"from {get_module_path(source_dir, module_str)} import {func}")

    # Import conditional router functions
    for edge in edges:
        edge_type = edge.get("type")
        if edge_type == "conditional":
            router_info = edge.get("router", {})
            module_str = router_info.get("module")
            func_name = router_info.get("function")
            if module_str and func_name:
                lines.append(f"from {get_module_path(source_dir, module_str)} import {func_name}")

    lines.append("")

    # ToolNode imports for tool_loop edges
    tool_node_names = []
    for edge in edges:
        if edge.get("type") == "tool_loop":
            tool_node = edge.get("tool_node", "tools")
            if tool_node not in tool_node_names:
                tool_node_names.append(tool_node)

    # Initialize graph
    lines += [
        "# Initialize StateGraph",
        f"workflow = StateGraph({state_class})",
        "",
        "# Add Nodes",
    ]

    for node_name, node_info in nodes.items():
        if "graphRef" in node_info:
            lines.append(f"workflow.add_node('{node_name}', {node_name}_app)")
        else:
            func = node_info.get("function", node_name)
            lines.append(f"workflow.add_node('{node_name}', {func})")

    # Add ToolNode for any tool_loop edges
    for tool_node_name in tool_node_names:
        tools_init = Path(source_dir) / "graphs" / "tools" / "__init__.py"
        tools_init.parent.mkdir(parents=True, exist_ok=True)
        if not tools_init.exists() or tools_init.stat().st_size == 0:
            tools_init.write_text("# Export tools list for ToolNode\ntools = []\n\n__all__ = ['tools']\n", encoding="utf-8")
        tools_module = get_module_path(source_dir, "graphs.tools")
        lines.append(f"# ToolNode configured with tools from {tools_module}")
        lines.append(f"from {tools_module} import tools")
        lines.append(f"workflow.add_node('{tool_node_name}', ToolNode(tools=tools))")


    lines.append("")

    # Collect interrupt_before nodes
    interrupt_nodes = []

    # Add edges
    lines.append("# Add Edges")
    for edge in edges:
        edge_type = edge.get("type", "standard")
        start_node = edge.get("start")
        start_token = "START" if start_node == "START" else f"'{start_node}'"

        if edge.get("interrupt_before"):
            end_node = edge.get("end") or edge.get("to")
            if end_node:
                interrupt_nodes.append(end_node)

        if edge_type == "standard":
            end_node = edge.get("end")
            end_token = "END" if end_node == "END" else f"'{end_node}'"
            lines.append(f"workflow.add_edge({start_token}, {end_token})")

        elif edge_type == "conditional":
            router_info = edge.get("router", {})
            router_func = router_info.get("function")
            mappings = edge.get("mappings", {})
            mapping_pairs = []
            for k, v in mappings.items():
                val_token = "END" if v == "END" else f"'{v}'"
                mapping_pairs.append(f"'{k}': {val_token}")
            mapping_dict_str = "{" + ", ".join(mapping_pairs) + "}"
            lines.append(f"workflow.add_conditional_edges(")
            lines.append(f"    {start_token},")
            lines.append(f"    {router_func},")
            lines.append(f"    {mapping_dict_str}")
            lines.append(")")

        elif edge_type == "supervisor_route":
            # Route based on configurable route_field written by supervisor node
            routes_to = edge.get("routes_to", [])
            end_node = edge.get("end")
            # Resolve route_field from the supervisor node config (default: 'next')
            supervisor_node_info = nodes.get(start_node, {})
            route_field = supervisor_node_info.get("route_field", "next")
            mapping_pairs = [f"'{r}': '{r}'" for r in routes_to]
            if end_node:
                mapping_pairs.append(f"'__end__': '{end_node}'")
            mapping_dict_str = "{" + ", ".join(mapping_pairs) + "}"
            lines.append(f"# Supervisor routing: dispatches based on state['{route_field}']")
            lines.append(f"workflow.add_conditional_edges(")
            lines.append(f"    {start_token},")
            # Works with both TypedDict (dict access) and Pydantic (attribute access)
            lines.append(f"    lambda state: state['{route_field}'] if isinstance(state, dict) else getattr(state, '{route_field}'),")
            lines.append(f"    {mapping_dict_str}")
            lines.append(")")
            # Add edges from each sub-agent back to the convergence node
            if end_node:
                end_token = "END" if end_node == "END" else f"'{end_node}'"
                for route in routes_to:
                    lines.append(f"workflow.add_edge('{route}', {end_token})")

        elif edge_type == "tool_loop":
            # LLM node → ToolNode → back to LLM node
            tool_node = edge.get("tool_node", "tools")
            end_node = edge.get("end", "END")
            end_token = "END" if end_node == "END" else f"'{end_node}'"
            lines.append(f"# Tool loop: {start_node} ↔ {tool_node}")
            lines.append(f"workflow.add_edge('{tool_node}', {start_token})")
            lines.append(f"workflow.add_conditional_edges(")
            lines.append(f"    {start_token},")
            # Detect tool calls from both TypedDict and Pydantic state
            lines.append(f"    lambda s: 'tools' if (s.get('tool_calls') if isinstance(s, dict) else getattr(s, 'tool_calls', None)) else '__end__',")
            lines.append(f"    {{'tools': '{tool_node}', '__end__': {end_token}}}")
            lines.append(")")

        elif edge_type == "fan_out":
            # Fan-out using LangGraph Send API — parallelises over a state field
            target_node = edge.get("target")
            fan_field = edge.get("field")
            item_key = edge.get("key", "item")
            end_node = edge.get("end")
            fn_name = f"_fan_out_{start_node}_to_{target_node}"
            lines.append(f"# Fan-out: Send each item in state['{fan_field}'] to '{target_node}' in parallel")
            lines.append(f"def {fn_name}(state):")
            lines.append(f"    items = state['{fan_field}'] if isinstance(state, dict) else getattr(state, '{fan_field}', [])")
            lines.append(f"    return [Send('{target_node}', {{'{item_key}': item}}) for item in items]")
            lines.append(f"workflow.add_conditional_edges(")
            lines.append(f"    {start_token},")
            lines.append(f"    {fn_name},")
            lines.append(f"    ['{target_node}']")
            lines.append(")")
            if end_node:
                end_token = "END" if end_node == "END" else f"'{end_node}'"
                lines.append(f"workflow.add_edge('{target_node}', {end_token})")

    lines.append("")
    lines.append("# Compile Application Workflow")

    compile_args = []
    if memory_type:
        compile_args.append("checkpointer=_checkpointer")
    if interrupt_nodes:
        nodes_repr = repr(interrupt_nodes)
        compile_args.append(f"interrupt_before={nodes_repr}")

    compile_call = f"app = workflow.compile({', '.join(compile_args)})"
    lines.append(compile_call)

    with open(graph_file, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Compiled and assembled workflow at: {graph_file}")
