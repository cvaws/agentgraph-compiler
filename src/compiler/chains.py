from pathlib import Path
from .utils import get_module_path, load_prompt


def generate_chain_placeholder(source_dir: str, name: str, chain_info: dict) -> None:
    """Creates a boilerplate runnable chain file if it does not exist.

    Reads optional fields:
    - llm: LLM model name (e.g. 'gpt-4o') — scaffolds commented-out LLM binding
    - temperature: float — included in the LLM comment block
    - prompt: template name to load from templates/ directory
    - tools: list of tool names to bind to the LLM
    """
    module_str = chain_info.get("module", f"graphs.chains.{name}")
    parts = module_str.split(".")
    chain_file = Path(source_dir) / f"{'/'.join(parts)}.py"
    chain_file.parent.mkdir(parents=True, exist_ok=True)

    if chain_file.exists():
        print(f"Chain {name} already exists. Skipping placeholder generation.")
        return

    runnable_name = chain_info.get("runnable", name)
    description = chain_info.get("description", "A placeholder runnable chain.")
    tools = chain_info.get("tools", [])
    llm_model = chain_info.get("llm", "")
    temperature = chain_info.get("temperature", 0.0)
    prompt_template_name = chain_info.get("prompt", "")

    imports = [
        "from langchain_core.prompts import ChatPromptTemplate",
        "from langchain_core.output_parsers import StrOutputParser",
    ]

    # Load prompt from templates/ if specified
    if prompt_template_name:
        prompt_name = Path(prompt_template_name).stem
        prompt_text = load_prompt(prompt_name)
    else:
        prompt_text = ""

    if prompt_text:
        system_msg = prompt_text.strip().replace('"""', '\\"\\"\\"')
        prompt_block = f'prompt = ChatPromptTemplate.from_messages([\n    ("system", """{system_msg}"""),\n    ("human", "{{input}}"),\n])'
    else:
        prompt_block = (
            'prompt = ChatPromptTemplate.from_messages([\n'
            '    ("system", "You are a helpful assistant."),\n'
            '    ("human", "{input}"),\n'
            '])'
        )

    provider = chain_info.get("provider", "openai").lower()
    if provider == "anthropic":
        import_stmt = "from langchain_anthropic import ChatAnthropic"
        class_name = "ChatAnthropic"
    elif provider == "ollama":
        import_stmt = "from langchain_ollama import ChatOllama"
        class_name = "ChatOllama"
    elif provider == "groq":
        import_stmt = "from langchain_groq import ChatGroq"
        class_name = "ChatGroq"
    else:
        import_stmt = "from langchain_openai import ChatOpenAI"
        class_name = "ChatOpenAI"

    # LLM binding comment block
    if llm_model:
        llm_comment = (
            f"# --- LLM Configuration ({provider.title()}) ---\n"
            f"# TODO: Uncomment and configure your preferred LLM provider:\n"
            f"# {import_stmt}\n"
            f"# llm = {class_name}(model=\"{llm_model}\", temperature={temperature})\n"
        )
    else:
        llm_comment = (
            "# --- LLM Configuration ---\n"
            "# TODO: Instantiate and configure your LLM here, e.g.:\n"
            f"# {import_stmt}\n"
            f"# llm = {class_name}(model=\"gpt-4o\", temperature=0)\n"
        )


    # Tool binding
    bind_str = ""
    if tools:
        tools_module = get_module_path(source_dir, "graphs.tools")
        tool_names_str = ", ".join(tools)
        imports.append(f"from {tools_module} import {tool_names_str}")
        bind_str = (
            f"\n# Bind tools to your LLM:\n"
            f"# model_with_tools = llm.bind_tools([{tool_names_str}])\n"
        )

    imports_str = "\n".join(imports)

    content = f'''"""
{description}
"""
{imports_str}

{llm_comment}{bind_str}

# --- Prompt Template ---
{prompt_block}

# --- Chain Definition ---
# Replace `StrOutputParser()` with your desired output parser.
# If using an LLM: {runnable_name} = prompt | llm | StrOutputParser()
{runnable_name} = prompt | StrOutputParser()
'''
    with open(chain_file, "w") as f:
        f.write(content)
    print(f"Scaffolded chain placeholder at: {chain_file}")
