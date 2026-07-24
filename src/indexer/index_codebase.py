#!/usr/bin/env python3
import os
import ast
import json
import re
import argparse

def parse_python_file(file_path):
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()

    try:
        tree = ast.parse(content, filename=file_path)
    except SyntaxError as e:
        return {"error": f"Syntax error: {e}"}

    imports = []
    classes = {}
    functions = {}

    for node in ast.walk(tree):
        # Imports
        if isinstance(node, ast.Import):
            for name in node.names:
                imports.append(name.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for name in node.names:
                imports.append(f"{module}.{name.name}" if module else name.name)

        # Classes
        elif isinstance(node, ast.ClassDef):
            end_line = getattr(node, 'end_lineno', node.lineno)
            classes[node.name] = {
                "startLine": node.lineno,
                "endLine": end_line,
                "methods": [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
            }

        # Functions (outside classes)
        elif isinstance(node, ast.FunctionDef):
            # Only top-level functions
            if hasattr(node, 'parent') and not isinstance(node.parent, ast.Module):
                continue
            end_line = getattr(node, 'end_lineno', node.lineno)
            functions[node.name] = {
                "startLine": node.lineno,
                "endLine": end_line
            }

    return {
        "type": "python",
        "imports": list(set(imports)),
        "classes": classes,
        "functions": functions
    }

def parse_typescript_file(file_path):
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()

    imports = []
    exports = {}

    import_pat = re.compile(r'import\s+.*?from\s+[\'"](.*?)[\'"]')
    export_pat = re.compile(r'export\s+(const|let|var|function|interface|type|class|async\s+function)\s+(\w+)')

    for idx, line in enumerate(lines, 1):
        # Extract imports
        imp_match = import_pat.search(line)
        if imp_match:
            imports.append(imp_match.group(1))

        # Extract exports/symbols
        exp_match = export_pat.search(line)
        if exp_match:
            symbol_type = exp_match.group(1)
            symbol_name = exp_match.group(2)
            exports[symbol_name] = {
                "type": symbol_type,
                "startLine": idx
            }

    return {
        "type": "typescript",
        "imports": list(set(imports)),
        "exports": exports
    }

def generate_graph(root_dir, ignore_dirs=None):
    if ignore_dirs is None:
        ignore_dirs = {".git", "node_modules", ".venv", "__pycache__", "dist", "build"}
        
    graph = {}
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Skip ignored folders in-place
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs]
        
        for filename in filenames:
            full_path = os.path.join(dirpath, filename)
            rel_path = os.path.relpath(full_path, root_dir)
            
            if filename.endswith(".py"):
                graph[rel_path] = parse_python_file(full_path)
            elif filename.endswith((".ts", ".tsx", ".js", ".jsx")):
                graph[rel_path] = parse_typescript_file(full_path)
                
    return graph

def main():
    parser = argparse.ArgumentParser(description="Generate a codebase symbol index graph.")
    parser.add_argument("--root", default=".", help="Project root directory to index")
    parser.add_argument("--output", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "codebase_graph.json"), help="Path to save the generated JSON index")
    args = parser.parse_args()

    root_abs = os.path.abspath(args.root)
    print(f"Indexing codebase at: {root_abs}")
    
    graph = generate_graph(root_abs)
    
    output_abs = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(output_abs), exist_ok=True)
    
    with open(output_abs, 'w', encoding='utf-8') as f:
        json.dump(graph, f, indent=2)
        
    print(f"Codebase index successfully generated at: {output_abs}")

if __name__ == "__main__":
    main()
