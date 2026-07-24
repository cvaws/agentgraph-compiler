"""
Runtime graph loader (EXPERIMENTAL).

This module provides a dynamic way to load a compiled LangGraph app without
running the compiler first. Useful for quick testing of generated graphs.

NOTE: The primary workflow is to run `forge compile <yaml>` first, then
`python <source_dir>/main.py`. This module is a convenience for ad-hoc testing.
"""
from pathlib import Path
import importlib
import sys


def load_compiled_app(source_dir: str):
    """Dynamically import and return the compiled LangGraph app from source_dir.

    Args:
        source_dir: The compiled output directory (e.g. 'my_agent').

    Returns:
        The compiled LangGraph `app` object.

    Raises:
        ImportError: If the compiled graphs/graph.py cannot be found.
    """
    source_path = Path(source_dir).resolve()
    project_root = source_path.parent

    # Add project root to sys.path so compiled modules can be imported
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    module_name = f"{source_dir.replace('/', '.').replace(chr(92), '.')}.graphs.graph"
    try:
        mod = importlib.import_module(module_name)
        return mod.app
    except ModuleNotFoundError as e:
        raise ImportError(
            f"Could not load compiled graph from '{module_name}'. "
            f"Run 'forge compile <yaml>' first to generate the scaffold.\n"
            f"Original error: {e}"
        ) from e
