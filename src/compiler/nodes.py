"""
Node scaffold generator for AgentGraph Compiler.

Generates node function stubs under graphs/nodes/<name>.py.
Supports sync and async node functions, and delegates supervisor nodes
to the dedicated supervisor generator.
"""
from pathlib import Path
from .utils import get_module_path


def generate_node_placeholder(source_dir: str, name: str, node_info: dict, state_class: str) -> None:
    """Creates a boilerplate node function file if it does not exist.

    Dispatches to the supervisor generator when node type is 'supervisor'.
    Scaffolds async functions when node_info contains async_fn: true.
    """
    # Delegate supervisor nodes to the dedicated generator
    if node_info.get("type") == "supervisor":
        from .supervisor import generate_supervisor_node
        generate_supervisor_node(source_dir, name, node_info, state_class)
        return

    module_str = node_info.get("module", f"graphs.nodes.{name}")
    parts = module_str.split(".")
    node_file = Path(source_dir) / f"{'/'.join(parts)}.py"
    node_file.parent.mkdir(parents=True, exist_ok=True)

    if node_file.exists():
        print(f"Node {name} already exists. Skipping placeholder generation.")
        return

    is_async = node_info.get("async_fn", False)
    function_name = node_info.get("function", name)
    chains = node_info.get("chains", []) or []
    description = node_info.get("description", f"Node handler for {name}.")

    # Build imports
    state_module = get_module_path(source_dir, "graphs.state")
    imports = [f"from {state_module} import {state_class}"]

    if chains:
        chains_module = get_module_path(source_dir, "graphs.chains")
        for chain in chains:
            imports.append(f"from {chains_module} import {chain}")

    imports_str = "\n".join(imports)

    fn_def = "async def" if is_async else "def"
    async_note = "\n    # This is an async node — use `await` for async LLM/tool calls." if is_async else ""

    content = f'''{imports_str}


{fn_def} {function_name}(state: {state_class}) -> dict:
    """
    {description}
    """{async_note}
    print("---RUNNING {'ASYNC ' if is_async else ''}NODE: {function_name}---")

    # Placeholder: implement node logic here and return a state update dict.
    return {{}}
'''
    node_file.write_text(content, encoding="utf-8")
    print(f"Scaffolded {'async ' if is_async else ''}node placeholder at: {node_file}")


def generate_human_review_node(source_dir: str, name: str, state_class: str) -> None:
    """Scaffold a human review node stub under graphs/nodes/<name>.py."""
    node_file = Path(source_dir) / "graphs" / "nodes" / f"{name}.py"
    node_file.parent.mkdir(parents=True, exist_ok=True)

    if node_file.exists():
        return

    state_module = get_module_path(source_dir, "graphs.state")
    content = f'''"""
Human-in-the-loop review node.
Invoked after an interrupt_before checkpoint pause.
"""
from {state_module} import {state_class}


def {name}(state: {state_class}) -> dict:
    """
    Pauses graph execution for human review/approval.
    Resume by calling: app.invoke(None, config={{"configurable": {{"thread_id": "..."}}}})
    Or update state first: app.update_state(config, {{"approved": True}})
    """
    print("---HUMAN REVIEW NODE: awaiting review input---")
    # TODO: Process human feedback from state or thread config
    return {{}}
'''
    node_file.write_text(content, encoding="utf-8")
    print(f"Scaffolded human review node stub at: {node_file}")
