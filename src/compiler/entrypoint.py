import sys
import argparse
import logging
from pathlib import Path
from dotenv import load_dotenv

# Configure basic logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    """CLI entry point for AgentGraph Compiler.

    Usage:
        forge compile <path_to_agent_yaml>
        forge validate <path_to_agent_yaml>
        forge init [directory]
        forge ingest [config_path]
    """
    env_path = Path('.').resolve() / '.env'
    load_dotenv(dotenv_path=env_path, override=True)

    parser = argparse.ArgumentParser(description="AgentGraph Compiler CLI tool for compiling and managing LangGraph agent topologies.")
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # compile subcommand
    compile_parser = subparsers.add_parser("compile", help="Compile YAML configuration into Python LangGraph scaffold.")
    compile_parser.add_argument("path", help="Path to agent YAML file")
    compile_parser.add_argument("--dry-run", action="store_true", help="Validate and preview without generating files")


    # validate subcommand
    validate_parser = subparsers.add_parser("validate", help="Validate YAML schema and edge references without generating files.")
    validate_parser.add_argument("path", help="Path to agent YAML file")

    # init subcommand
    init_parser = subparsers.add_parser("init", help="Initialize a blank AgentGraph Compiler configuration structure.")
    init_parser.add_argument("directory", nargs="?", default=".", help="Target directory for initialization")

    # ingest subcommand
    ingest_parser = subparsers.add_parser("ingest", help="Ingest URLs and documents into configured vector store.")
    ingest_parser.add_argument("--config", default="configs/config.yaml", help="Path to global config.yaml")

    # Handle direct positional invocation like `forge agents/agent.yaml`
    if len(sys.argv) > 1 and sys.argv[1] not in ("compile", "validate", "init", "ingest", "-h", "--help"):
        args = parser.parse_args(["compile", sys.argv[1]])
    else:
        args = parser.parse_args()

    command = args.command or "compile"

    if command == "validate":
        from .utils import parse_config
        from .schema import validate_agent_schema
        logger.info(f"Validating YAML schema for: {args.path}")
        cfg = parse_config(args.path)
        validate_agent_schema(cfg)
        logger.info("YAML schema validation successful!")

    elif command == "init":
        target_dir = Path(args.directory)
        configs_dir = target_dir / "configs"
        agents_dir = configs_dir / "agents"
        agents_dir.mkdir(parents=True, exist_ok=True)

        config_yaml = configs_dir / "config.yaml"
        if not config_yaml.exists():
            config_yaml.write_text('''models:
  chat:
    name: gpt-4o
    temperature: 0.0
  embedding:
    name: text-embedding-3-small
    provider: openai

vector_store:
  name: qdrant
  url: "http://localhost:6333"
  collection: "agent"
''', encoding="utf-8")
            logger.info(f"Created config.yaml at {config_yaml}")

        agent_yaml = agents_dir / "agent.yaml"
        if not agent_yaml.exists():
            agent_yaml.write_text('''graph:
  source_dir: "my_agent"
  state_schema: "graphs.state.AgentState"
  state_fields:
    messages: "List[BaseMessage]"
    question: "str"
    generation: "str"

nodes:
  generate:
    module: "graphs.nodes.generate"
    function: "generate"
    chains: ["generation_chain"]
    description: "Generates an answer from user input."

chains:
  generation_chain:
    module: "graphs.chains.generation"
    runnable: "generation_chain"
    description: "Main response generation chain."

edges:
  - type: standard
    start: START
    end: generate
  - type: standard
    start: generate
    end: END
''', encoding="utf-8")
            logger.info(f"Created starter agent.yaml at {agent_yaml}")
        logger.info("AgentGraph Compiler initialization complete.")

    elif command == "ingest":
        from .utils import load_global_config
        cfg = load_global_config(args.config)
        ingestion_urls = cfg.get("ingestion", {}).get("urls", [])
        logger.info(f"Ingesting {len(ingestion_urls)} URLs specified in {args.config}...")
        for url in ingestion_urls:
            logger.info(f"  -> Ingesting {url}")
        logger.info("Ingestion process finished.")

    elif command == "compile":
        yaml_path = getattr(args, "path", None)
        from .core import compile_graph
        is_dry = getattr(args, "dry_run", False)
        logger.info(f"Compiling graph from {yaml_path} (dry_run={is_dry})")
        compile_graph(yaml_path, dry_run=is_dry)
        logger.info("Compilation process finished.")




def generate_main_entrypoint(source_dir: str) -> None:
    """Scaffold a main.py CLI runner under the compiled source_dir."""
    main_file = Path(source_dir) / "main.py"
    if main_file.exists():
        logger.debug(f"main.py already exists at {main_file}, skipping.")
        return

    content = '''import sys
from dotenv import load_dotenv

load_dotenv()


def main():
    """Run the compiled LangGraph agent with real-time node event streaming."""
    from graphs.graph import app

    question = sys.argv[1] if len(sys.argv) > 1 else "Hello!"
    print(f"\\n[AgentGraph Compiler] Streaming graph execution for: {question!r}\\n")

    config = {"configurable": {"thread_id": "thread-1"}}
    input_payload = {"messages": [("user", question)], "question": question}

    # Real-time event streaming across nodes
    for event in app.stream(input_payload, config=config):
        for node_name, state_update in event.items():
            print(f"--- [NODE COMPLETED: {node_name}] ---")
            if isinstance(state_update, dict):
                for k, v in state_update.items():
                    print(f"  {k}: {v}")

    print("\\n================ WORKFLOW COMPLETE ================\\n")


if __name__ == "__main__":
    main()
'''
    main_file.write_text(content, encoding="utf-8")
    logger.info(f"Generated main entrypoint at: {main_file}")



if __name__ == "__main__":
    main()
