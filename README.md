# Grafeo Memory Prototype

Prototype project for evaluating [Grafeo](https://github.com/GrafeoDB/grafeo) as a lightweight graph layer for OpenClaw memory / knowledge / project tracking.

## Why this exists

Tom Dörr shared Grafeo on X: https://x.com/tom_doerr/status/2050684436723736844

Initial check on this VPS showed:

- Grafeo embedded Python package works here today.
- Host has 2 vCPU, ~8GB RAM, ~28GB disk free at time of check.
- Python and Node are available.
- Rust/Cargo is not installed.
- Docker is not installed or inaccessible.

## First target use case

Model OpenClaw memory as a graph:

- people
- groups
- projects
- reminders
- relationships
- `mentioned_in`
- `depends_on`
- `blocked_by`
- `owns`
- `last_touched`

## Recommended approach

Start tool-first, not Grafeo-first:

1. Use existing graph ingestion/query frameworks to avoid custom plumbing.
2. Evaluate LlamaIndex PropertyGraphIndex first on a tiny Markdown set.
3. Treat Grafeo as an optional storage engine/cache after extraction quality is proven.
4. Evaluate Graphiti for temporal agent memory, and GraphRAG/LightRAG for book/research Markdown.
5. Only install Docker or Rust/Cargo if we decide standalone server mode is worth it.

See [`TOOLING_RESEARCH.md`](TOOLING_RESEARCH.md) for the shortlist and recommendation.

## Quick smoke test

```bash
python3 scripts/smoke_grafeo.py
```

The script installs Grafeo into a local `.deps/` target folder if missing, then inserts and queries a simple graph node.

## Project status

See [`PROJECT_PROGRESS.md`](PROJECT_PROGRESS.md).
