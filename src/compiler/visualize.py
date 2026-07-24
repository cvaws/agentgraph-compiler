import os
from pathlib import Path
import subprocess

def generate_graphviz(dot_source: str, output_path: str = "graph.png") -> None:
    """Generate a PNG image from a DOT graph description.
    Requires Graphviz (`dot`) to be installed in the environment.
    """
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dot = out_path.with_suffix('.dot')
    tmp_dot.write_text(dot_source, encoding='utf-8')
    try:
        subprocess.run(["dot", "-Tpng", str(tmp_dot), "-o", str(out_path)], check=True)
    finally:
        if tmp_dot.exists():
            tmp_dot.unlink()

def visualize_state_graph(state_graph) -> None:
    """Convenience wrapper that extracts a DOT representation from a LangGraph
    StateGraph (if the object provides a `draw` method) and renders it.
    """
    if hasattr(state_graph, "draw"):
        dot = state_graph.draw()
        generate_graphviz(dot, output_path="graph.png")
    else:
        raise AttributeError("Provided state_graph does not have a 'draw' method for visualization.")
