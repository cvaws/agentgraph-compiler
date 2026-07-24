import sys
from pathlib import Path

from .utils import parse_config, get_module_path, load_global_config
from .state import generate_state_schema, check_state_compatibility
from .schema import validate_agent_schema
from .chains import generate_chain_placeholder
from .tools import generate_tool_placeholder
from .nodes import generate_node_placeholder
from .edges import generate_router_placeholder, generate_graph_orchestration
from .entrypoint import generate_main_entrypoint
from .documenter import generate_flowchart_documentation

def create_directories(source_dir: str, edges: list, nodes: dict, chains: dict, tools: dict):
    """Creates the nodes, chains, state, and router folders under the specified source directory."""
    paths = []
    
    # Add nodes folders
    for node_name, node_info in nodes.items():
        if "graphRef" in node_info:
            continue
        module_str = node_info.get("module", f"graphs.nodes.{node_name}")
        parts = module_str.split(".")
        if len(parts) > 1:
            paths.append(Path(source_dir) / "/".join(parts[:-1]))
            
    # Add chains folders
    for chain_name, chain_info in chains.items():
        module_str = chain_info.get("module", f"graphs.chains.{chain_name}")
        parts = module_str.split(".")
        if len(parts) > 1:
            paths.append(Path(source_dir) / "/".join(parts[:-1]))

    # Add tools folders
    for tool_name, tool_info in tools.items():
        module_str = tool_info.get("module", f"graphs.tools.{tool_name}")
        parts = module_str.split(".")
        if len(parts) > 1:
            paths.append(Path(source_dir) / "/".join(parts[:-1]))
            
    # Check conditional edge router modules
    for edge in edges:
        if edge.get("type") == "conditional":
            router_module = edge.get("router", {}).get("module", "")
            if router_module:
                parts = router_module.split(".")
                if len(parts) > 1:
                    paths.append(Path(source_dir) / "/".join(parts[:-1]))

    # Deduplicate and create folders
    unique_paths = list(set(paths))
    for path in unique_paths:
        path.mkdir(parents=True, exist_ok=True)
        # Create __init__.py if it doesn't exist
        init_file = path / "__init__.py"
        if not init_file.exists():
            init_file.touch()

    # Create root package init
    root_init = Path(source_dir) / "__init__.py"
    if not root_init.exists():
        root_init.touch()

    # Create graphs package init
    graphs_init = Path(source_dir) / "graphs" / "__init__.py"
    if not graphs_init.exists() or graphs_init.stat().st_size == 0:
        with open(graphs_init, "w") as f:
            f.write("from .graph import app\n\n__all__ = [\"app\"]\n")

def update_package_imports(source_dir: str, nodes: dict, chains: dict, edges: list, tools: dict = None):
    """Updates node, chain, and router __init__.py files with correct exports."""
    if tools is None:
        tools = {}
        
    # Nodes init grouped by package folder
    node_packages = {}
    for node_name, node_info in nodes.items():
        if "graphRef" in node_info:
            continue
        func = node_info.get("function", node_name)
        module_str = node_info.get("module", f"graphs.nodes.{node_name}")
        parts = module_str.split(".")
        if len(parts) > 1:
            folder_path = Path(source_dir) / "/".join(parts[:-1])
            if folder_path not in node_packages:
                node_packages[folder_path] = []
            node_packages[folder_path].append((module_str, func))

    for folder_path, exports in node_packages.items():
        init_file = folder_path / "__init__.py"
        imports = []
        names = []
        for mod, func in exports:
            imports.append(f"from {get_module_path(source_dir, mod)} import {func}")
            names.append(f'"{func}"')
            
        content = f'''# Auto-generated package exports
{"\n".join(imports)}

__all__ = [
    {",\n    ".join(names)}
]
'''
        with open(init_file, "w") as f:
            f.write(content)

    # Chains init grouped by package folder
    chain_packages = {}
    for chain_name, chain_info in chains.items():
        runnable = chain_info.get("runnable", chain_name)
        module_str = chain_info.get("module", f"graphs.chains.{chain_name}")
        parts = module_str.split(".")
        if len(parts) > 1:
            folder_path = Path(source_dir) / "/".join(parts[:-1])
            if folder_path not in chain_packages:
                chain_packages[folder_path] = []
            chain_packages[folder_path].append((module_str, runnable))

    for folder_path, exports in chain_packages.items():
        init_file = folder_path / "__init__.py"
        imports = []
        names = []
        for mod, runnable in exports:
            imports.append(f"from {get_module_path(source_dir, mod)} import {runnable}")
            names.append(f'"{runnable}"')
            
        content = f'''# Auto-generated package exports
{"\n".join(imports)}

__all__ = [
    {",\n    ".join(names)}
]
'''
        with open(init_file, "w") as f:
            f.write(content)

    # Tools init grouped by package folder
    tool_packages = {}
    for tool_name, tool_info in tools.items():
        func = tool_info.get("function", tool_name)
        module_str = tool_info.get("module", f"graphs.tools.{tool_name}")
        parts = module_str.split(".")
        if len(parts) > 1:
            folder_path = Path(source_dir) / "/".join(parts[:-1])
            if folder_path not in tool_packages:
                tool_packages[folder_path] = []
            tool_packages[folder_path].append((module_str, func))

    for folder_path, exports in tool_packages.items():
        init_file = folder_path / "__init__.py"
        imports = []
        names = []
        func_names = []
        for mod, func in exports:
            imports.append(f"from {get_module_path(source_dir, mod)} import {func}")
            names.append(f'"{func}"')
            func_names.append(func)
            
        names.append('"tools"')
        tools_list_str = f"tools = [{', '.join(func_names)}]"
        content = f'''# Auto-generated package exports
{"\n".join(imports)}

{tools_list_str}

__all__ = [
    {",\n    ".join(names)}
]
'''
        with open(init_file, "w") as f:
            f.write(content)


    # Routers init
    router_packages = {}
    for edge in edges:
        if edge.get("type") == "conditional":
            router_info = edge.get("router", {})
            module_str = router_info.get("module", "")
            func_name = router_info.get("function")
            if module_str and func_name:
                parts = module_str.split(".")
                if len(parts) > 1:
                    folder_path = Path(source_dir) / "/".join(parts[:-1])
                    if folder_path not in router_packages:
                        router_packages[folder_path] = []
                    router_packages[folder_path].append((module_str, func_name))

    for folder_path, exports in router_packages.items():
        init_file = folder_path / "__init__.py"
        imports = []
        names = []
        for mod, func in exports:
            imports.append(f"from {get_module_path(source_dir, mod)} import {func}")
            names.append(f'"{func}"')
            
        content = f'''# Auto-generated package exports
{"\n".join(imports)}

__all__ = [
    {",\n    ".join(names)}
]
'''
        with open(init_file, "w") as f:
            f.write(content)
    print("Updated node, chain, tool, and router package __init__.py exports.")

def compile_graph(yaml_path: str, global_config: dict = None, dry_run: bool = False, parent_source_dir: str = None) -> dict:
    """Compiles a single graph configuration and recursively handles subgraphs.

    Reads top-level YAML keys:
    - graph.memory       → checkpointer config passed to graph.py generation
    - graph.shared_fields → annotated in generated state.py
    - retriever          → stored on config for node generators (future use)
    """
    if global_config is None:
        global_config = load_global_config()

    config = parse_config(yaml_path)
    validate_agent_schema(config)

    graph_conf = config.get("graph", {})
    raw_source_dir = graph_conf.get("source_dir", "src")
    if parent_source_dir and not raw_source_dir.startswith(parent_source_dir):
        source_dir = f"{parent_source_dir}/{raw_source_dir}"
        graph_conf["source_dir"] = source_dir
    else:
        source_dir = raw_source_dir

    if dry_run:
        print(f"[DRY RUN] Validated YAML spec for '{yaml_path}' (target: {source_dir}). No files were generated or modified.")
        return config

    yaml_dir = Path(yaml_path).parent

    # Merge global models/retriever settings into agent config if not explicitly set
    chat_models = global_config.get("models", {}).get("chat", {})
    default_llm = chat_models.get("name", "gpt-4o")
    default_temp = chat_models.get("temperature", 0.0)

    retriever_conf = config.get("retriever", {})
    if not retriever_conf and "vector_store" in global_config:
        vs = global_config["vector_store"]
        emb = global_config.get("models", {}).get("embedding", {})
        config["retriever"] = {
            "provider": vs.get("name", "qdrant"),
            "collection": vs.get("collection", "agent"),
            "embedding_model": emb.get("name", "text-embedding-3-small"),
            "top_k": 4
        }

    state_schema = graph_conf.get("state_schema", "graphs.state.GraphState")
    state_fields = graph_conf.get("state_fields", {})
    shared_fields = graph_conf.get("shared_fields", [])
    memory_config = graph_conf.get("memory", {})
    state_type = graph_conf.get("state_type", "typeddict")

    nodes = config.get("nodes", {})
    chains = config.get("chains", {})
    edges = config.get("edges", [])
    tools = config.get("tools", {})

    # Apply default LLM & temp to nodes/chains if missing
    for n_name, n_info in nodes.items():
        if n_info.get("type") == "supervisor" and "llm" not in n_info:
            n_info["llm"] = default_llm

    for c_name, c_info in chains.items():
        if "llm" not in c_info:
            c_info["llm"] = default_llm
        if "temperature" not in c_info:
            c_info["temperature"] = default_temp

    state_class = state_schema.split(".")[-1]

    print(f"Starting compilation process for {yaml_path} targeting '{source_dir}'...")

    # Compile subgraphs recursively (resolving relative to parent YAML dir & scoped under source_dir)
    subgraphs = {}
    for node_name, node_info in nodes.items():
        if "graphRef" in node_info:
            ref_path = Path(node_info["graphRef"])
            if not ref_path.is_absolute():
                target_path = yaml_dir / ref_path
                if not target_path.exists():
                    # Fallback to CWD if relative to parent dir doesn't exist
                    target_path = Path(node_info["graphRef"])
            else:
                target_path = ref_path

            sub_config = compile_graph(str(target_path), global_config=global_config, dry_run=dry_run, parent_source_dir=source_dir)
            subgraphs[node_name] = sub_config
            
            # Perform state compatibility check between parent and sub-agent

            sub_fields = sub_config.get("graph", {}).get("state_fields", {})
            check_state_compatibility(state_fields, sub_fields, node_name)

    create_directories(source_dir, edges, nodes, chains, tools)
    generate_state_schema(source_dir, state_schema, state_fields, shared_fields, state_type=state_type)

    # Generate chain placeholders
    for chain_name, chain_info in chains.items():
        generate_chain_placeholder(source_dir, chain_name, chain_info)

    # Generate tool placeholders
    for tool_name, tool_info in tools.items():
        generate_tool_placeholder(source_dir, tool_name, tool_info)

    # Generate node placeholders (includes supervisor dispatch)
    for node_name, node_info in nodes.items():
        if "graphRef" not in node_info:
            generate_node_placeholder(source_dir, node_name, node_info, state_class)

    # Generate router placeholders for conditional edges
    for edge in edges:
        if edge.get("type") == "conditional":
            generate_router_placeholder(source_dir, edge, state_class)

    update_package_imports(source_dir, nodes, chains, edges, tools)
    generate_graph_orchestration(
        source_dir, state_schema, nodes, edges, subgraphs, memory_config
    )
    generate_main_entrypoint(source_dir)
    generate_flowchart_documentation(source_dir, edges, nodes, subgraphs, tools)

    print(f"Finished compilation process for {yaml_path} targeting '{source_dir}'.")
    return config


def main():
    if len(sys.argv) < 2:
        print("Usage: python -m compiler <path_to_agent_yaml>")
        sys.exit(1)
        
    yaml_path = sys.argv[1]
    compile_graph(yaml_path)
    print("Compilation completed successfully!")
