# PROJECT_PROGRESS.md — Grafeo Memory Prototype

## Current status

- Project created to track Grafeo evaluation for OpenClaw memory / knowledge graph work.
- Initial embedded Python smoke test succeeded in a temporary package target:
  - `from grafeo import GrafeoDB`
  - inserted `(:Person {name: 'Alice', age: 30})`
  - queried `MATCH (p:Person) RETURN p.name, p.age`
- No persistent Grafeo database has been committed/created yet.
- Tooling research completed: see `TOOLING_RESEARCH.md`.
- Recommendation changed: do **not** build deterministic ingestion first; run a tool-first extraction/query trial with LlamaIndex PropertyGraphIndex before investing in Grafeo-specific plumbing.
- Scope deliberately narrowed after JPop pushback: Grafeo should be a relationship-aware index/cache, not a replacement for Markdown memory, semantic search, or book/chapter full-text retrieval.

## Environment notes

- Host: OpenClaw VPS (`jpop`), Ubuntu/Linux x86_64.
- CPU: 2 vCPU AMD EPYC.
- RAM: ~8GB total.
- Disk: ~28GB free at first check.
- Python: 3.12 available.
- Node: 22 available.
- Cargo/Rust: not installed.
- Docker: not installed or inaccessible.
- Possible local workstation lane: JPop's 16GB / 500GB M3 MacBook Air is a good lightweight graph-work box for NetworkX/igraph, Gephi/Cytoscape/Graphviz, and bounded Neo4j Desktop/Docker trials. Use it when local visualization or heavier extraction experiments make more sense than stressing the VPS.

## Open decisions

0. **Build vs adopt:** custom Grafeo ingestion/query plumbing vs existing graph-RAG/memory frameworks.
   - Recommendation: evaluate LlamaIndex PropertyGraphIndex first; Graphiti second for temporal agent memory; GraphRAG/LightRAG for book/research corpora. Keep Grafeo as optional storage engine, not assumed center.
1. **Embedding language:** Python first vs Node first.
   - Recommendation: Python first because smoke test already works and is fastest to explore.
2. **Persistence:** in-memory only vs file-backed `.grafeo` database.
   - Recommendation: start in-memory, then test file-backed under `data/`.
3. **Schema shape:** direct memory graph vs project/task-only graph first.
   - Recommendation: start with project/task/reminder graph; easier to validate quickly.
4. **Integration boundary:** standalone sidecar service vs embedded library inside OpenClaw tooling.
   - Recommendation: embedded first; sidecar only if multiple processes need shared access.

## Candidate graph model

### Node labels

- `Person`
- `Group`
- `Project`
- `Reminder`
- `MemoryFile`
- `Topic`
- `Decision`
- `Task`

### Edge types

- `MENTIONED_IN`
- `OWNS`
- `RELATED_TO`
- `DEPENDS_ON`
- `BLOCKED_BY`
- `REQUESTED_BY`
- `TRACKED_IN`
- `LAST_TOUCHED`

### Seed example

- `Person {name: "JPop"}`
- `Project {name: "Grafeo Memory Prototype"}`
- `Topic {name: "OpenClaw graph memory"}`
- `JPop -[:REQUESTED]-> Project`
- `Project -[:RELATED_TO]-> Topic`

## Next steps

See `IMPLEMENTATION_PLAN.md` for the phased plan.

Immediate next phase:

1. Run a tiny LlamaIndex PropertyGraphIndex trial over a few Markdown files.
2. Compare `SimpleLLMPathExtractor`, `DynamicLLMPathExtractor`, and `SchemaLLMPathExtractor` for project/reminder/person facts.
3. Inspect provenance/source text quality and query usefulness.
4. Only then decide whether to export/adapt the graph into Grafeo.
5. Separately evaluate Graphiti for temporal agent-memory fit, and GraphRAG/LightRAG for book/research Markdown.

## Useful links

- Grafeo repo: https://github.com/GrafeoDB/grafeo
- Grafeo server: https://github.com/GrafeoDB/grafeo-server
- Grafeo website/docs: https://grafeo.dev/
- Source tweet: https://x.com/tom_doerr/status/2050684436723736844

## Notes / preferences

- Keep this lightweight and reversible.
- Do not install Docker/Rust just to explore unless JPop explicitly asks.
- Avoid turning this into infra before proving graph memory is useful.
- For book Markdown/RAG corpora, keep full text in semantic/vector/keyword search; use graph storage only for metadata/relationships that help route which books, chapters, projects, reminders, or people to inspect.
- Personal-management graphing is likely overkill until relationships matter more than attributes: roughly 50+ people/projects/notes with messy cross-links or hundreds-to-thousands of nodes where flat Markdown/spreadsheets stop answering useful path/relationship questions.
