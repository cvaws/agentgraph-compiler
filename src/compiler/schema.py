"""
Pydantic schema definitions and validation for AgentGraph Compiler agent YAML files.
"""
from typing import Dict, List, Any, Optional, Literal
from pydantic import BaseModel, Field, model_validator


class GraphMetaConfig(BaseModel):
    source_dir: str = "src"
    state_schema: str = "graphs.state.GraphState"
    state_fields: Dict[str, str] = Field(default_factory=dict)
    shared_fields: List[str] = Field(default_factory=list)
    memory: Dict[str, Any] = Field(default_factory=dict)
    # "typeddict" is the LangGraph-native type; "pydantic" is the legacy option
    state_type: Literal["typeddict", "pydantic"] = "typeddict"


class NodeConfig(BaseModel):
    module: Optional[str] = None
    function: Optional[str] = None
    type: Optional[str] = None
    llm: Optional[str] = None
    provider: Optional[str] = None
    system_prompt: Optional[str] = None
    routes_to: Optional[List[str]] = None
    route_field: str = "next"           # state field used to route supervisor dispatch
    graphRef: Optional[str] = None
    chains: Optional[List[str]] = Field(default_factory=list)
    description: Optional[str] = None
    async_fn: bool = False              # set true to scaffold `async def` node functions


class ChainConfig(BaseModel):
    module: Optional[str] = None
    runnable: Optional[str] = None
    llm: Optional[str] = None
    provider: Optional[str] = None
    temperature: Optional[float] = None
    prompt: Optional[str] = None
    tools: Optional[List[str]] = Field(default_factory=list)
    description: Optional[str] = None


class EdgeConfig(BaseModel):
    type: str = "standard"
    start: str
    end: Optional[str] = None
    router: Optional[Dict[str, str]] = None
    mappings: Optional[Dict[str, str]] = None
    routes_to: Optional[List[str]] = None
    interrupt_before: Optional[bool] = None
    # fan_out edge fields
    target: Optional[str] = None       # node to fan out to
    field: Optional[str] = None        # state field (iterable) to fan out over
    key: Optional[str] = None          # key name for each item in the Send payload
    tool_node: Optional[str] = None    # for tool_loop edges


class AgentYAMLSchema(BaseModel):
    version: Optional[str] = "1.0"
    graph: GraphMetaConfig = Field(default_factory=GraphMetaConfig)
    nodes: Dict[str, NodeConfig] = Field(default_factory=dict)
    chains: Dict[str, ChainConfig] = Field(default_factory=dict)
    edges: List[EdgeConfig] = Field(default_factory=list)
    tools: Dict[str, Any] = Field(default_factory=dict)
    retriever: Optional[Dict[str, Any]] = None


def validate_agent_schema(raw_config: dict) -> AgentYAMLSchema:
    """Validate raw dictionary loaded from YAML against AgentYAMLSchema.

    Checks:
    - Pydantic structure & field types
    - Node reference targets in edges exist in the nodes dictionary or are START/END
    - supervisor_route edges declare the route_field on state_fields
    - fan_out edges declare required fields (target, field)
    """
    validated = AgentYAMLSchema.model_validate(raw_config or {})

    defined_nodes = set(validated.nodes.keys())
    valid_targets = defined_nodes | {"START", "END"}
    state_fields = set(validated.graph.state_fields.keys())

    for idx, edge in enumerate(validated.edges):
        if edge.start not in valid_targets:
            raise ValueError(
                f"Edge [{idx}] start node '{edge.start}' is not defined in nodes "
                f"(defined: {sorted(defined_nodes)})"
            )

        if edge.end and edge.end not in valid_targets:
            raise ValueError(
                f"Edge [{idx}] end node '{edge.end}' is not defined in nodes "
                f"(defined: {sorted(defined_nodes)})"
            )

        if edge.routes_to:
            for route in edge.routes_to:
                if route not in valid_targets:
                    raise ValueError(
                        f"Edge [{idx}] routes_to target '{route}' is not defined in nodes "
                        f"(defined: {sorted(defined_nodes)})"
                    )

        if edge.mappings:
            for key, target in edge.mappings.items():
                if target not in valid_targets:
                    raise ValueError(
                        f"Edge [{idx}] mapping target '{target}' for key '{key}' is not defined in nodes"
                    )

        if edge.type == "supervisor_route":
            # Determine the route_field from the source supervisor node
            supervisor_node = validated.nodes.get(edge.start)
            route_field = supervisor_node.route_field if supervisor_node else "next"
            if state_fields and route_field not in state_fields:
                raise ValueError(
                    f"Edge [{idx}] supervisor_route requires '{route_field}' in state_fields, "
                    f"but it is not declared. Add '{route_field}: str' to graph.state_fields."
                )

        if edge.type == "fan_out":
            if not edge.target:
                raise ValueError(
                    f"Edge [{idx}] fan_out requires a 'target' node to fan out to."
                )
            if not edge.field:
                raise ValueError(
                    f"Edge [{idx}] fan_out requires a 'field' (state field to iterate over)."
                )
            if edge.target not in valid_targets:
                raise ValueError(
                    f"Edge [{idx}] fan_out target '{edge.target}' is not defined in nodes."
                )

    return validated
