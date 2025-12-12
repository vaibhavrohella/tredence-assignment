from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class NodeDefinition(BaseModel):
    name: str
    tool: str
    config: Dict[str, Any] = Field(default_factory=dict)


class GraphDefinition(BaseModel):
    nodes: List[NodeDefinition]
    edges: Dict[str, List[str]]
    start_at: str


class NodeOutput(BaseModel):
    state_update: Dict[str, Any] = Field(default_factory=dict)
    next_node: Optional[str] = None
    stop: bool = False
    log: Optional[str] = None


@dataclass
class RunRecord:
    run_id: str
    graph_id: str
    state: Dict[str, Any]
    logs: List[Dict[str, Any]] = field(default_factory=list)
    status: str = "running"


class GraphEngine:
    def __init__(self) -> None:
        self.tool_registry: Dict[str, Callable[..., Any]] = {}
        self.graphs: Dict[str, GraphDefinition] = {}
        self.runs: Dict[str, RunRecord] = {}

    def register_tool(self, name: str, func: Callable[..., Any]) -> None:
        self.tool_registry[name] = func

    def create_graph(self, graph_def: GraphDefinition) -> str:
        graph_id = str(uuid4())
        self.graphs[graph_id] = graph_def
        return graph_id

    def _get_graph(self, graph_id: str) -> GraphDefinition:
        graph = self.graphs.get(graph_id)
        if graph is None:
            raise KeyError(f"Graph {graph_id} not found")
        return graph

    async def _execute_node(
        self, node_def: NodeDefinition, state: Dict[str, Any]
    ) -> NodeOutput:
        tool = self.tool_registry.get(node_def.tool)
        if tool is None:
            raise KeyError(f"Tool {node_def.tool} not registered")

        try:
            if asyncio.iscoroutinefunction(tool):
                result = await tool(state, **node_def.config)
            else:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(None, tool, state, **node_def.config)
        except Exception as exc:  # pragma: no cover - surfaced in log
            return NodeOutput(
                stop=True,
                log=f"Node {node_def.name} failed: {exc}",
                state_update={"error": str(exc)},
            )

        if isinstance(result, NodeOutput):
            return result
        if isinstance(result, dict):
            return NodeOutput(**result)
        return NodeOutput(state_update={"result": result})

    async def run_graph(
        self, graph_id: str, initial_state: Dict[str, Any]
    ) -> RunRecord:
        graph = self._get_graph(graph_id)
        node_lookup = {n.name: n for n in graph.nodes}
        current = graph.start_at

        run_id = str(uuid4())
        record = RunRecord(
            run_id=run_id,
            graph_id=graph_id,
            state=dict(initial_state),
            logs=[],
            status="running",
        )
        self.runs[run_id] = record

        while current:
            node_def = node_lookup.get(current)
            if node_def is None:
                record.logs.append({"node": current, "log": "Missing node definition"})
                record.status = "failed"
                break

            output = await self._execute_node(node_def, record.state)
            record.state.update(output.state_update)
            record.logs.append(
                {
                    "node": current,
                    "log": output.log or "",
                    "state_snapshot": dict(record.state),
                }
            )

            if output.stop:
                record.status = "stopped"
                break

            next_candidates = graph.edges.get(current, [])
            if output.next_node:
                current = output.next_node
            elif next_candidates:
                current = next_candidates[0]
            else:
                current = None

        if record.status == "running":
            record.status = "completed"
        return record

    def get_run(self, run_id: str) -> RunRecord:
        run = self.runs.get(run_id)
        if run is None:
            raise KeyError(f"Run {run_id} not found")
        return run

