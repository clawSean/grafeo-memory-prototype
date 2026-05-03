# PROJECT_PROGRESS.md — Grafeo Memory Prototype

## Current status

- Project created to track Grafeo evaluation for OpenClaw memory / knowledge graph work.
- Initial embedded Python smoke test succeeded in a temporary package target:
  - `from grafeo import GrafeoDB`
  - inserted `(:Person {name: 'Alice', age: 30})`
  - queried `MATCH (p:Person) RETURN p.name, p.age`
- No persistent Grafeo database has been committed/created yet.

## Environment notes

- Host: OpenClaw VPS (`jpop`), Ubuntu/Linux x86_64.
- CPU: 2 vCPU AMD EPYC.
- RAM: ~8GB total.
- Disk: ~28GB free at first check.
- Python: 3.12 available.
- Node: 22 available.
- Cargo/Rust: not installed.
- Docker: not installed or inaccessible.

## Open decisions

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

1. Add a file-backed smoke test under `data/grafeo-memory.grafeo`.
2. Research actual Python binding support for persistence, upserts, uniqueness, and query language maturity.
3. Draft `schema/v0.md` for the smallest useful project/reminder/person graph.
4. Build deterministic ingestion from `PROJECT_PROGRESS.md` and `memory/reminders/reminders.md` only.
5. Write the first useful query: active projects + related reminders + requester + source file.

## Useful links

- Grafeo repo: https://github.com/GrafeoDB/grafeo
- Grafeo server: https://github.com/GrafeoDB/grafeo-server
- Grafeo website/docs: https://grafeo.dev/
- Source tweet: https://x.com/tom_doerr/status/2050684436723736844

## Notes / preferences

- Keep this lightweight and reversible.
- Do not install Docker/Rust just to explore unless JPop explicitly asks.
- Avoid turning this into infra before proving graph memory is useful.
