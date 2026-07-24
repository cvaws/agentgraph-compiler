"""
Supervisor node scaffold generator.

Generates an LLM-driven supervisor node that reads the user's message,
decides which sub-agent to invoke, and writes the `next` field on state.
"""
from pathlib import Path
from .utils import get_module_path, load_prompt


def generate_supervisor_node(source_dir: str, name: str, node_info: dict, state_class: str) -> None:
    """Scaffold a supervisor node under graphs/nodes/<name>.py."""
    module_str = node_info.get("module", f"graphs.nodes.{name}")
    parts = module_str.split(".")
    node_file = Path(source_dir) / f"{'/'.join(parts)}.py"
    node_file.parent.mkdir(parents=True, exist_ok=True)

    if node_file.exists():
        print(f"Supervisor node '{name}' already exists. Skipping placeholder generation.")
        return

    llm_model = node_info.get("llm", "gpt-4o")
    routes_to = node_info.get("routes_to", [])
    description = node_info.get("description", f"Supervisor node: routes requests to {routes_to}.")
    function_name = node_info.get("function", name)
    state_module = get_module_path(source_dir, "graphs.state")

    # Load system prompt from template if specified, otherwise inline placeholder
    system_prompt_field = node_info.get("system_prompt", "")
    if system_prompt_field:
        prompt_name = Path(system_prompt_field).stem
        system_prompt_text = load_prompt(prompt_name) or _default_supervisor_prompt(routes_to)
    else:
        system_prompt_text = _default_supervisor_prompt(routes_to)

    routes_repr = repr(routes_to)

    provider = node_info.get("provider", "openai").lower()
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

    content = f'''"""
{description}
"""
from {state_module} import {state_class}
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# --- LLM Configuration ({provider.title()}) ---
# Uncomment and configure the LLM of your choice:
# {import_stmt}
# llm = {class_name}(model="{llm_model}", temperature=0)

VALID_ROUTES = {routes_repr}

SYSTEM_PROMPT = """\\
{system_prompt_text}
"""

supervisor_prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "{{input}}"),
])

# supervisor_chain = supervisor_prompt | llm | StrOutputParser()


def {function_name}(state: {state_class}) -> dict:
    """
    {description}

    Reads the latest message from state, calls the LLM to decide routing,
    and returns {{"next": "<sub_agent_name>"}}.
    """
    print("---SUPERVISOR: deciding route---")

    # Extract the latest user input from state
    messages = getattr(state, "messages", [])
    user_input = messages[-1].content if messages else getattr(state, "question", "")

    # TODO: Uncomment once LLM is configured:
    # decision = supervisor_chain.invoke({{"input": user_input}}).strip()
    # if decision not in VALID_ROUTES:
    #     decision = VALID_ROUTES[0]  # fallback to first route

    # Placeholder: always route to first option until LLM is wired up
    decision = VALID_ROUTES[0] if VALID_ROUTES else "END"
    print(f"  -> Routing to: {{decision}}")

    return {{"next": decision}}
'''

    node_file.write_text(content, encoding="utf-8")
    print(f"Scaffolded supervisor node at: {node_file}")


def _default_supervisor_prompt(routes_to: list) -> str:
    routes_list = "\n".join(f"- {r}" for r in routes_to)
    return (
        f"You are an AI supervisor. Route the user request to one of:\n"
        f"{routes_list}\n\n"
        "Reply with ONLY the sub-agent name. No explanation."
    )
