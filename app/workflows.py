from __future__ import annotations

from typing import Any, Dict, List

from .engine import GraphDefinition, NodeDefinition, NodeOutput


# ----- Tool implementations -----
def split_text_tool(state: Dict[str, Any], chunk_size: int = 120) -> NodeOutput:
    text = state.get("text", "")
    if not isinstance(text, str):
        return NodeOutput(stop=True, log="text must be a string", state_update={"error": "text must be a string"})

    chunks: List[str] = []
    cursor = 0
    while cursor < len(text):
        chunk = text[cursor : cursor + chunk_size]
        chunks.append(chunk.strip())
        cursor += chunk_size

    return NodeOutput(
        state_update={"chunks": chunks},
        log=f"Split into {len(chunks)} chunk(s)",
    )


def generate_summaries_tool(
    state: Dict[str, Any], max_summary_length: int = 80
) -> NodeOutput:
    chunks: List[str] = state.get("chunks", [])
    summaries = []
    for chunk in chunks:
        summary = chunk[:max_summary_length].strip()
        summaries.append(summary)
    return NodeOutput(
        state_update={"summaries": summaries},
        log=f"Generated {len(summaries)} summary snippets",
    )


def merge_summaries_tool(state: Dict[str, Any]) -> NodeOutput:
    summaries: List[str] = state.get("summaries", [])
    merged = " ".join(summaries)
    return NodeOutput(state_update={"draft_summary": merged}, log="Merged summaries")


def refine_summary_tool(state: Dict[str, Any], target_length: int = 240) -> NodeOutput:
    draft = state.get("draft_summary", "")
    if not isinstance(draft, str):
        return NodeOutput(stop=True, log="draft_summary missing", state_update={"error": "draft_summary missing"})

    if len(draft) <= target_length:
        return NodeOutput(
            state_update={"final_summary": draft},
            log="Summary within target length",
            stop=True,
        )

    refined = draft[:target_length].rstrip()
    # Loop by staying on the same node until the summary fits.
    return NodeOutput(
        state_update={"draft_summary": refined},
        next_node="refine_summary",
        log="Trimmed summary; looping to refine again",
    )


# ----- Sample graph builder -----
def build_summarization_graph() -> GraphDefinition:
    nodes = [
        NodeDefinition(name="split_text", tool="split_text"),
        NodeDefinition(name="summarize_chunks", tool="generate_summaries"),
        NodeDefinition(name="merge_summaries", tool="merge_summaries"),
        NodeDefinition(name="refine_summary", tool="refine_summary"),
    ]
    edges = {
        "split_text": ["summarize_chunks"],
        "summarize_chunks": ["merge_summaries"],
        "merge_summaries": ["refine_summary"],
        "refine_summary": [],  # terminal unless next_node forces loop
    }
    return GraphDefinition(nodes=nodes, edges=edges, start_at="split_text")

