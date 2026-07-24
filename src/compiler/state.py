"""
State schema generator for AgentGraph Compiler.

Supports two generation modes:
- typeddict (default) — LangGraph-native TypedDict with Annotated reducers
- pydantic            — Pydantic BaseModel (legacy, for advanced serialisation needs)
"""
from pathlib import Path


# ---------------------------------------------------------------------------
# TypedDict state (LangGraph-native)
# ---------------------------------------------------------------------------

def generate_typeddict_state(source_dir: str, schema_name: str, fields: dict, shared_fields: list = None) -> None:
    """Generates graphs/state.py as a TypedDict — the LangGraph-native approach.

    `TypedDict` with `Annotated[..., reducer]` fields is the pattern used in
    all official LangGraph examples and the one that composes most cleanly with
    `add_messages`, `add`, and custom reducer functions.
    """
    state_file = Path(source_dir) / "graphs" / "state.py"
    state_file.parent.mkdir(parents=True, exist_ok=True)

    class_name = schema_name.split(".")[-1]
    shared_fields = shared_fields or []

    # Preserve existing file if fields haven't changed
    if state_file.exists():
        existing_code = state_file.read_text(encoding="utf-8")
        if f"class {class_name}(TypedDict):" in existing_code:
            all_present = all(f"    {fname}:" in existing_code for fname in fields.keys())
            if all_present:
                print(f"State schema for {class_name} unchanged. Preserving existing {state_file}.")
                return

    needs_list = any("List[" in v for v in fields.values())
    needs_base_message = any("BaseMessage" in v for v in fields.values())
    needs_any = any("Any" in v for v in fields.values())
    needs_optional = any("Optional[" in v for v in fields.values())

    typing_parts = ["TypedDict"]
    if needs_list:
        typing_parts.append("List")
    if needs_any:
        typing_parts.append("Any")
    if needs_optional:
        typing_parts.append("Optional")
    if needs_base_message:
        typing_parts.append("Annotated")

    lines = ["# Auto-generated state schema — TypedDict (LangGraph-native)"]
    lines.append(f"from typing import {', '.join(typing_parts)}")
    if needs_base_message:
        lines.append("from langchain_core.messages import BaseMessage")
        lines.append("from langgraph.graph.message import add_messages")
    lines.append("")

    if shared_fields:
        lines.append(f"# Shared fields (read/write accessible to sub-agents): {shared_fields}")

    lines.append(f"class {class_name}(TypedDict):")

    if not fields:
        lines.append("    pass")
    else:
        for field_name, field_type in fields.items():
            if "BaseMessage" in field_type:
                # Use add_messages reducer for message history fields
                lines.append(
                    f"    {field_name}: Annotated[{field_type}, add_messages]"
                )
            elif field_type.strip() in ("str", "int", "float", "bool", "dict", "Any"):
                lines.append(f"    {field_name}: {field_type}")
            elif "List[" in field_type or "Optional[" in field_type:
                lines.append(f"    {field_name}: {field_type}")
            else:
                lines.append(f"    {field_name}: {field_type}")

    state_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated TypedDict state schema at: {state_file}")


# ---------------------------------------------------------------------------
# Pydantic state (legacy / advanced serialization)
# ---------------------------------------------------------------------------

def generate_pydantic_state(source_dir: str, schema_name: str, fields: dict, shared_fields: list = None) -> None:
    """Generates graphs/state.py as a Pydantic BaseModel.

    Use this when you need full Pydantic validation, serialization,
    or custom validators on your state class.
    """
    state_file = Path(source_dir) / "graphs" / "state.py"
    state_file.parent.mkdir(parents=True, exist_ok=True)

    class_name = schema_name.split(".")[-1]
    shared_fields = shared_fields or []

    # Preserve existing file if fields haven't changed
    if state_file.exists():
        existing_code = state_file.read_text(encoding="utf-8")
        if f"class {class_name}(BaseModel):" in existing_code:
            all_present = all(f"    {fname}:" in existing_code for fname in fields.keys())
            if all_present:
                print(f"State schema for {class_name} unchanged. Preserving existing {state_file}.")
                return

    needs_list = any("List[" in v for v in fields.values())
    needs_base_message = any("BaseMessage" in v for v in fields.values())
    needs_any = any("Any" in v for v in fields.values())
    needs_optional = any("Optional[" in v for v in fields.values())

    typing_parts = []
    if needs_list:
        typing_parts.append("List")
    if needs_any:
        typing_parts.append("Any")
    if needs_optional:
        typing_parts.append("Optional")
    if needs_base_message:
        typing_parts.append("Annotated")

    lines = ["# Auto-generated state schema — Pydantic BaseModel"]
    lines.append("from pydantic import BaseModel, Field")
    if typing_parts:
        lines.append(f"from typing import {', '.join(typing_parts)}")
    if needs_base_message:
        lines.append("from langchain_core.messages import BaseMessage")
        lines.append("from langgraph.graph.message import add_messages")
    lines.append("")

    if shared_fields:
        lines.append(f"# Shared fields (read/write accessible to sub-agents): {shared_fields}")

    lines.append(f"class {class_name}(BaseModel):")

    if not fields:
        lines.append("    pass")
    else:
        for field_name, field_type in fields.items():
            if "BaseMessage" in field_type:
                lines.append(
                    f"    {field_name}: Annotated[{field_type}, add_messages] = Field("
                    f"default_factory=list, description='Message history with add_messages reducer')"
                )
            elif "List" in field_type:
                lines.append(
                    f"    {field_name}: {field_type} = Field(default_factory=list, description='Generated field')"
                )
            elif field_type.strip() in ("str", "Optional[str]"):
                lines.append(
                    f"    {field_name}: {field_type} = Field(default='', description='Generated field')"
                )
            elif field_type.strip() in ("int", "float"):
                lines.append(
                    f"    {field_name}: {field_type} = Field(default=0, description='Generated field')"
                )
            elif field_type.strip() == "bool":
                lines.append(
                    f"    {field_name}: {field_type} = Field(default=False, description='Generated field')"
                )
            elif field_type.strip() == "dict":
                lines.append(
                    f"    {field_name}: {field_type} = Field(default_factory=dict, description='Generated field')"
                )
            else:
                lines.append(
                    f"    {field_name}: {field_type} = Field(..., description='Generated field')"
                )

    state_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated Pydantic state schema at: {state_file}")


# ---------------------------------------------------------------------------
# Unified dispatcher
# ---------------------------------------------------------------------------

def generate_state_schema(
    source_dir: str,
    schema_name: str,
    fields: dict,
    shared_fields: list = None,
    state_type: str = "typeddict",
) -> None:
    """Dispatcher: generates either a TypedDict or Pydantic state schema.

    Args:
        source_dir:    Target output directory.
        schema_name:   Dotted class path, e.g. 'graphs.state.AgentState'.
        fields:        Mapping of field_name → type string.
        shared_fields: Fields readable/writable by sub-agents (annotated in docstring).
        state_type:    'typeddict' (default, LangGraph-native) or 'pydantic'.
    """
    if state_type == "pydantic":
        generate_pydantic_state(source_dir, schema_name, fields, shared_fields)
    else:
        generate_typeddict_state(source_dir, schema_name, fields, shared_fields)


# ---------------------------------------------------------------------------
# State compatibility checker
# ---------------------------------------------------------------------------

def check_state_compatibility(parent_fields: dict, sub_fields: dict, sub_agent_name: str) -> dict:
    """Compare parent graph state fields against a sub-agent's state fields.

    Returns a dict summary containing:
    - matches: list of fields present in both with matching types
    - type_mismatches: list of tuples (field, parent_type, sub_type)
    - missing_in_parent: list of sub-agent fields not declared on parent
    """
    matches = []
    type_mismatches = []
    missing_in_parent = []

    for sub_field, sub_type in sub_fields.items():
        if sub_field in parent_fields:
            parent_type = parent_fields[sub_field]
            if parent_type.strip() == sub_type.strip():
                matches.append(sub_field)
            else:
                type_mismatches.append((sub_field, parent_type, sub_type))
        else:
            missing_in_parent.append(sub_field)

    if type_mismatches or missing_in_parent:
        print(f"WARNING: State schema mismatch detected for sub-agent '{sub_agent_name}':")
        if type_mismatches:
            for f_name, p_t, s_t in type_mismatches:
                print(f"  - Field '{f_name}': parent expects {p_t}, sub-agent expects {s_t}")
        if missing_in_parent:
            print(f"  - Missing on parent state: {missing_in_parent}")

    return {
        "matches": matches,
        "type_mismatches": type_mismatches,
        "missing_in_parent": missing_in_parent,
    }
