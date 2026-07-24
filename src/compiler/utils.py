import yaml
import logging
from pathlib import Path
from typing import Callable, Any

# Configure module-level logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def parse_config(yaml_path: str) -> dict:
    """Load the YAML configuration file and return a dictionary."""
    with open(yaml_path, "r") as f:
        return yaml.safe_load(f) or {}


def load_global_config(global_config_path: str = "configs/config.yaml") -> dict:
    """Load the global configuration file if it exists, otherwise return empty dict."""
    path = Path(global_config_path)
    if path.exists():
        return parse_config(str(path))
    return {}


def get_module_path(source_dir: str, module_str: str) -> str:
    """Adjust import module string relative to the target source_dir.

    Converts filesystem path separators to Python dotted module notation so
    nested source directories (e.g. 'my_agent/adaptive_rag') produce valid
    module paths (e.g. 'my_agent.adaptive_rag.graphs.state').
    """
    # Convert filesystem separators to Python dotted notation
    source_module = source_dir.replace("/", ".").replace("\\", ".")
    local_prefixes = ("graphs", "routers")
    if source_module and source_module != "src":
        for prefix in local_prefixes:
            if module_str.startswith(prefix):
                return f"{source_module}.{module_str}"
    return module_str


def load_prompt(prompt_name: str) -> str:
    """Load a prompt template file from the templates directory.
    Returns the raw string content.
    """
    prompt_path = Path(__file__).parent / "templates" / f"{prompt_name}.prompt"
    if not prompt_path.exists():
        logger.warning(f"Prompt file {prompt_path} not found. Returning empty string.")
        return ""
    return prompt_path.read_text(encoding="utf-8")


def handle_errors(func: Callable) -> Callable:
    """Decorator that logs exceptions and re‑raises them.
    Used for node, chain, and tool functions.
    """
    def wrapper(*args, **kwargs) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.exception(f"Error in {func.__name__}: {e}")
            raise
    return wrapper
