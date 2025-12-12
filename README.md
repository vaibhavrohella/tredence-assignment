# Minimal Agent Workflow Engine

Backend assignment implemented with FastAPI. It provides a tiny workflow/graph engine with stateful node execution, a tool registry, and a sample summarization workflow.

## Features
- Define graphs with nodes (tool-backed functions), edges, and a start node.
- Shared mutable state flows between nodes.
- Branching/looping supported via `next_node` from node output.
- In-memory tool registry and run tracking.
- Sample summarization workflow (split → summarize → merge → refine with loop).

## Quickstart
1. Install deps (prefer a virtualenv):
   ```bash
   pip install -r requirements.txt
   ```
2. Run the API:
   ```bash
   uvicorn app.main:app --reload
   ```
3. Check health:
   ```bash
   curl http://localhost:8000/health
   ```
   Response includes `sample_graph_id` for the built-in workflow.

## API
- `POST /graph/create` – Create a graph. Body matches the schema in `app/models.py`.
- `POST /graph/run` – Run a graph with `graph_id` and `initial_state`.
- `GET /graph/state/{run_id}` – Inspect state/logs of a prior run.

Node outputs can set `next_node` to branch/loop and `stop=True` to halt.

## Sample Run
```bash
curl -X POST http://localhost:8000/graph/run \
  -H "Content-Type: application/json" \
  -d "{\"graph_id\": \"<sample_graph_id>\", \"initial_state\": {\"text\": \"This is a short example text that will be split and summarized.\"}}"
```

## What to improve with more time
- Persist graphs/runs to a database.
- Add WebSocket streaming for step-by-step logs.
- Richer branching conditions and guards on edges.
- Background task runner for long-running nodes.

