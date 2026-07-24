import textwrap
from pathlib import Path

def generate_mermaid_graph(nodes: dict, edges: list, subgraphs: dict, prefix: str = "") -> tuple[list[str], list[str], list[str], list[str], list[str]]:
    """Helper to recursively generate Mermaid flowchart nodes and edges for nested subgraphs."""
    lines = []
    normal_nodes = []
    cognitive_nodes = []
    router_nodes = []
    supervisor_nodes = []
    
    for node_name, node_info in nodes.items():
        node_id = f"{prefix}{node_name}"
        if "graphRef" in node_info:
            sub_config = subgraphs.get(node_name, {})
            sub_nodes = sub_config.get("nodes", {})
            sub_edges = sub_config.get("edges", {})
            sub_subgraphs = sub_config.get("_subgraphs", {})
            
            desc = node_info.get("description", f"Sub-graph: {node_info['graphRef']}")
            lines.append(f'    subgraph {node_id} ["{node_name} ({desc})"]')
            lines.append("        direction TB")
            
            sub_lines, sub_norm, sub_cog, sub_rout, sub_sup = generate_mermaid_graph(
                sub_nodes, sub_edges, sub_subgraphs, prefix=f"{node_id}__"
            )
            for sl in sub_lines:
                lines.append(f"        {sl}")
            lines.append("    end")
            
            # Subgraph START and END are styles
            lines.append(f"    style {node_id}__START fill:#2ecc71,stroke:#fff,stroke-width:2px,color:#fff")
            lines.append(f"    style {node_id}__END fill:#e74c3c,stroke:#fff,stroke-width:2px,color:#fff")
            
            normal_nodes.extend(sub_norm)
            cognitive_nodes.extend(sub_cog)
            router_nodes.extend(sub_rout)
            supervisor_nodes.extend(sub_sup)
        else:
            is_supervisor = node_info.get("type") == "supervisor"
            node_chains = node_info.get("chains", [])

            if is_supervisor:
                supervisor_nodes.append(node_id)
            elif node_chains:
                cognitive_nodes.append(node_id)
            else:
                normal_nodes.append(node_id)
                
            desc = node_info.get("description", "")
            if desc:
                wrapped_desc = textwrap.fill(desc, width=40).replace("\n", "\\n")
                if is_supervisor:
                    lines.append(f'    {node_id}{{{{"Supervisor: {node_name}\\n({wrapped_desc})"}}}}')
                else:
                    lines.append(f'    {node_id}["{node_name}\\n({wrapped_desc})"]')
            else:
                if is_supervisor:
                    lines.append(f'    {node_id}{{{{"Supervisor: {node_name}"}}}}')
                else:
                    lines.append(f'    {node_id}["{node_name}"]')
                
    # Process edges
    for edge in edges:
        start_node = edge.get("start")
        if start_node == "START":
            start_token = f"{prefix}START"
            if not prefix:
                lines.append(f"    {start_token}([START])")
        else:
            start_node_info = nodes.get(start_node, {})
            if start_node_info and "graphRef" in start_node_info:
                start_token = f"{prefix}{start_node}__END"
            else:
                start_token = f"{prefix}{start_node}"
                
        if edge.get("type") == "standard":
            end_node = edge.get("end")
            if end_node == "END":
                end_token = f"{prefix}END"
                if not prefix:
                    lines.append(f"    {end_token}([END])")
            else:
                end_node_info = nodes.get(end_node, {})
                if end_node_info and "graphRef" in end_node_info:
                    end_token = f"{prefix}{end_node}__START"
                else:
                    end_token = f"{prefix}{end_node}"
            lines.append(f"    {start_token} --> {end_token}")

        elif edge.get("type") == "conditional":
            router_info = edge.get("router", {})
            router_func = router_info.get("function", "router")
            router_id = f"{prefix}{router_func}"
            router_nodes.append(router_id)

            lines.append(f"    {start_token} --> {router_id}{{{router_func}}}")

            mappings = edge.get("mappings", {})
            for key, val in mappings.items():
                if val == "END":
                    target_token = f"{prefix}END"
                    if not prefix:
                        lines.append(f"    {target_token}([END])")
                else:
                    val_node_info = nodes.get(val, {})
                    if val_node_info and "graphRef" in val_node_info:
                        target_token = f"{prefix}{val}__START"
                    else:
                        target_token = f"{prefix}{val}"
                lines.append(f"    {router_id} -.->|{key}| {target_token}")

        elif edge.get("type") == "supervisor_route":
            # Draw dashed edges from supervisor to each sub-agent entry point
            routes_to = edge.get("routes_to", [])
            end_node = edge.get("end")

            for route in routes_to:
                route_node_info = nodes.get(route, {})
                if route_node_info and "graphRef" in route_node_info:
                    route_token = f"{prefix}{route}__START"
                else:
                    route_token = f"{prefix}{route}"
                lines.append(f"    {start_token} -.->|{route}| {route_token}")

            # Draw edges from each sub-agent exit back to convergence node
            if end_node:
                if end_node == "END":
                    end_token = f"{prefix}END"
                    if not prefix:
                        lines.append(f"    {end_token}([END])")
                else:
                    end_token = f"{prefix}{end_node}"
                for route in routes_to:
                    route_node_info = nodes.get(route, {})
                    if route_node_info and "graphRef" in route_node_info:
                        route_exit_token = f"{prefix}{route}__END"
                    else:
                        route_exit_token = f"{prefix}{route}"
                    lines.append(f"    {route_exit_token} --> {end_token}")

        elif edge.get("type") == "tool_loop":
            # Draw loop: llm_node ↔ tool_node
            tool_node = edge.get("tool_node", "tools")
            end_node = edge.get("end", "END")
            tool_id = f"{prefix}{tool_node}"
            normal_nodes.append(tool_id)
            lines.append(f'    {tool_id}["{tool_node}\\n(ToolNode)"]')
            lines.append(f"    {start_token} -.->|use tools| {tool_id}")
            lines.append(f"    {tool_id} --> {start_token}")
            if end_node == "END":
                end_token = f"{prefix}END"
                if not prefix:
                    lines.append(f"    {end_token}([END])")
            else:
                end_token = f"{prefix}{end_node}"
            lines.append(f"    {start_token} -.->|done| {end_token}")

                
    return lines, normal_nodes, cognitive_nodes, router_nodes, supervisor_nodes

def collect_nodes_directory(nodes: dict, subgraphs: dict, tools: dict = None, prefix: str = "") -> list:
    """Recursively collects metadata for all nodes and tools to build a comprehensive directory table."""
    if tools is None:
        tools = {}
    rows = []
    for node_name, node_info in nodes.items():
        display_name = f"{prefix}{node_name}"
        if "graphRef" in node_info:
            desc = node_info.get("description", f"Sub-graph: {node_info['graphRef']}")
            rows.append((display_name, "[Subgraph]", "None", desc))
            
            sub_config = subgraphs.get(node_name, {})
            sub_nodes = sub_config.get("nodes", {})
            sub_subgraphs = sub_config.get("_subgraphs", {})
            rows.extend(collect_nodes_directory(sub_nodes, sub_subgraphs, prefix=f"{display_name} -> "))
        else:
            func = node_info.get("function", node_name)
            chains = ", ".join(node_info.get("chains", [])) or "None"
            desc = node_info.get("description", "No description provided.")
            rows.append((display_name, func, chains, desc))
            
    # At the root level, append registered tools
    if not prefix and tools:
        for tool_name, tool_info in tools.items():
            func = tool_info.get("function", tool_name)
            desc = tool_info.get("description", "No description provided.")
            rows.append((tool_name, f"[Tool] {func}", "None", desc))
            
    return rows

def generate_flowchart_documentation(source_dir: str, edges: list, nodes: dict, subgraphs: dict = None, tools: dict = None):
    """Generates a flowchart.md visual documentation file under target source_dir using Mermaid."""
    if subgraphs is None:
        subgraphs = {}
    if tools is None:
        tools = {}
    flowchart_file = Path(source_dir) / "flowchart.md"
    
    lines = [
        "# Workflow Flowchart",
        "",
        "This flowchart represents the compiled execution DAG of the agent.",
        "",
        "```mermaid",
        "flowchart TD",
    ]
    
    mermaid_lines, normal_nodes, cognitive_nodes, router_nodes, supervisor_nodes = generate_mermaid_graph(nodes, edges, subgraphs)
    for ml in mermaid_lines:
        lines.append(ml)
        
    lines.append("")
    lines.append("    %% Styling Rules")
    lines.append("    style START fill:#2ecc71,stroke:#fff,stroke-width:2px,color:#fff")
    lines.append("    style END fill:#e74c3c,stroke:#fff,stroke-width:2px,color:#fff")
    
    if normal_nodes:
        lines.append("    classDef nodeStyle fill:#2980b9,stroke:#fff,stroke-width:2px,color:#fff;")
        lines.append(f"    class {','.join(list(set(normal_nodes)))} nodeStyle;")
        
    if cognitive_nodes:
        lines.append("    classDef cognitiveStyle fill:#8e44ad,stroke:#fff,stroke-width:2px,color:#fff;")
        lines.append(f"    class {','.join(list(set(cognitive_nodes)))} cognitiveStyle;")

    if supervisor_nodes:
        lines.append("    classDef supervisorStyle fill:#d35400,stroke:#fff,stroke-width:2px,color:#fff;")
        lines.append(f"    class {','.join(list(set(supervisor_nodes)))} supervisorStyle;")

    if router_nodes:
        lines.append("    classDef routerStyle fill:#f39c12,stroke:#fff,stroke-width:2px,color:#fff;")
        lines.append(f"    class {','.join(list(set(router_nodes)))} routerStyle;")

        
    lines.append("```")
    lines.append("")
    
    # Append Nodes Detail Table
    lines.append("## Node Directory")
    lines.append("")
    lines.append("| Node | Function | Chains | Description |")
    lines.append("| :--- | :--- | :--- | :--- |")
    rows = collect_nodes_directory(nodes, subgraphs, tools)
    for display_name, func, chains, desc in rows:
        lines.append(f"| **{display_name}** | `{func}` | `{chains}` | {desc} |")
    
    with open(flowchart_file, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Generated visual flowchart documentation at: {flowchart_file}")
