from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from .engine import GraphDefinition, NodeDefinition, RunRecord


class GraphCreateRequest(GraphDefinition):
    """Request shape mirrors GraphDefinition for simplicity."""


class GraphCreateResponse(BaseModel):
    graph_id: str


class GraphRunRequest(BaseModel):
    graph_id: str
    initial_state: Dict[str, Any] = Field(default_factory=dict)


class GraphRunResponse(BaseModel):
    run_id: str
    state: Dict[str, Any]
    logs: List[Dict[str, Any]]
    status: str


class RunStateResponse(BaseModel):
    run_id: str
    graph_id: str
    state: Dict[str, Any]
    logs: List[Dict[str, Any]]
    status: str


def run_record_to_response(record: RunRecord) -> RunStateResponse:
    return RunStateResponse(
        run_id=record.run_id,
        graph_id=record.graph_id,
        state=record.state,
        logs=record.logs,
        status=record.status,
    )

