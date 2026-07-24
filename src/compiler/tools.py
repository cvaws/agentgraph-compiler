from pathlib import Path

def generate_tool_placeholder(source_dir: str, name: str, tool_info: dict):
    """Creates a boilerplate LangChain tool function file if it does not exist."""
    module_str = tool_info.get("module", f"graphs.tools.{name}")
    parts = module_str.split(".")
    tool_file = Path(source_dir) / f"{'/'.join(parts)}.py"
    tool_file.parent.mkdir(parents=True, exist_ok=True)
    
    if tool_file.exists():
        print(f"Tool {name} already exists. Skipping placeholder generation.")
        return

    function_name = tool_info.get("function", name)
    description = tool_info.get("description", f"A boilerplate LangChain tool: {name}.")
    source_type = tool_info.get("source", "")

    if source_type == "mcp":
        server_url = tool_info.get("server_url", "http://localhost:8000/mcp")
        content = f'''"""
MCP Tool Client scaffold for {name}.
Connects to external MCP Server at {server_url}.
"""
from langchain_core.tools import tool

@tool
def {function_name}(query: str) -> str:
    """
    {description} (MCP Tool Client)
    """
    print("---RUNNING MCP TOOL: {function_name} -> {server_url}---")
    # TODO: Initialize MCP Client session and call remote tool
    return f"MCP Tool response from {server_url} for: {{query}}"
'''
    else:
        content = f'''from langchain_core.tools import tool

@tool
def {function_name}(query: str) -> str:
    """
    {description}
    """
    print("---RUNNING TOOL: {function_name}---")
    
    # Placeholder: return string output
    return "Placeholder response from tool: {function_name}"
'''
    with open(tool_file, "w") as f:
        f.write(content)
    print(f"Scaffolded tool placeholder at: {tool_file}")

