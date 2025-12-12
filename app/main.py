from __future__ import annotations

from typing import Any, Dict

from fastapi import FastAPI, HTTPException

from .engine import GraphEngine
from .models import (
    GraphCreateRequest,
    GraphCreateResponse,
    GraphRunRequest,
    GraphRunResponse,
    RunStateResponse,
    run_record_to_response,
)
from . import workflows

app = FastAPI(title="Minimal Agent Workflow Engine")
engine = GraphEngine()

# Register built-in tools
engine.register_tool("split_text", workflows.split_text_tool)
engine.register_tool("generate_summaries", workflows.generate_summaries_tool)
engine.register_tool("merge_summaries", workflows.merge_summaries_tool)
engine.register_tool("refine_summary", workflows.refine_summary_tool)

# Create a sample graph on startup for quick usage
sample_graph_id = engine.create_graph(workflows.build_summarization_graph())


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok", "sample_graph_id": sample_graph_id}


@app.post("/graph/create", response_model=GraphCreateResponse)
async def create_graph(payload: GraphCreateRequest) -> GraphCreateResponse:
    graph_id = engine.create_graph(payload)
    return GraphCreateResponse(graph_id=graph_id)


@app.post("/graph/run", response_model=GraphRunResponse)
async def run_graph(payload: GraphRunRequest) -> GraphRunResponse:
    try:
        record = await engine.run_graph(payload.graph_id, payload.initial_state)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return GraphRunResponse(
        run_id=record.run_id,
        state=record.state,
        logs=record.logs,
        status=record.status,
    )


@app.get("/graph/state/{run_id}", response_model=RunStateResponse)
async def get_run_state(run_id: str) -> RunStateResponse:
    try:
        record = engine.get_run(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return run_record_to_response(record)

