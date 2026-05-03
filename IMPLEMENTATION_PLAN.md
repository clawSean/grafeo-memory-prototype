# Grafeo Memory Prototype — Phased Implementation Plan

## Goal

Evaluate whether OpenClaw should use an existing graph-ingestion / graph-RAG framework, Grafeo, or both as a relationship layer over the existing Markdown-first memory/project system.

Core principle: **Markdown remains source of truth; any graph is a derived index/cache for relationship-aware context assembly.**

Update after tooling research: **do not build custom Grafeo ingestion first.** Evaluate existing extraction/query frameworks first, especially LlamaIndex PropertyGraphIndex, Graphiti, Microsoft GraphRAG, and LightRAG. See `TOOLING_RESEARCH.md`.

---

## Phase -1 — Tooling Fit Check: Avoid Rebuilding the Wheel

### Objective

Evaluate existing graph ingestion / graph-RAG / agent-memory frameworks before writing custom Grafeo ingestion or query plumbing.

### Implementation work

- Create `TOOLING_RESEARCH.md` with candidates and recommendation.
- Run a tiny LlamaIndex PropertyGraphIndex trial over selected Markdown files.
- Compare free-form vs schema-guided KG extraction.
- Inspect source provenance and query outputs.
- Decide whether Grafeo is needed as storage after extraction/query quality is proven.

### Research questions

1. Can LlamaIndex PropertyGraphIndex replace our planned ingestion/query CLI?
2. Does Graphiti already solve temporal agent memory better than a custom Grafeo layer?
3. Should book/research Markdown use Microsoft GraphRAG or LightRAG instead of Grafeo?
4. Which tools are Neo4j-only versus portable or exportable?
5. Can any candidate preserve source spans/provenance well enough for OpenClaw memory?

### Success criteria

- We have a shortlist with concrete tradeoffs.
- We avoid writing custom ingestion until an existing tool has failed a small practical trial.
- Grafeo is treated as optional storage, not an assumed center.

---

## Phase 0 — Baseline + Fit Check

### Objective

Confirm Grafeo is technically viable on this VPS and define what success means before building ingestion.

### Implementation work

- Keep embedded Python smoke test working.
- Add file-backed persistence smoke test under `data/`.
- Confirm basic query language support available through Python binding.
- Document installed package behavior and limitations.

### Research questions

1. Which query language is most mature through the Python binding: GQL, Cypher, or native API?
2. Does file-backed persistence work reliably without server mode?
3. What are Grafeo's upsert / merge semantics, if any?
4. How does Grafeo handle IDs, uniqueness, labels, and property indexes?
5. What features are actually present in the prebuilt Python package versus only in Rust feature flags?

### Success criteria

- We can create, persist, reopen, query, and update a small graph.
- We know whether embedded mode is enough for initial OpenClaw integration.

---

## Phase 1 — Schema v0: Project / Reminder / Person Graph

### Objective

Design the smallest graph schema that gives useful answers without ingesting everything.

### Implementation work

- Create `schema/v0.md`.
- Define stable node keys:
  - `person:telegram:6566057320`
  - `project:grafeo-memory-prototype`
  - `file:memory/reminders/reminders.md`
  - `group:telegram:-5214118361`
- Define initial node labels:
  - `Person`
  - `Group`
  - `Project`
  - `Reminder`
  - `MemoryFile`
  - `Topic`
  - `Task`
  - `Decision`
- Define initial edge types:
  - `REQUESTED_BY`
  - `MENTIONED_IN`
  - `TRACKED_IN`
  - `RELATED_TO`
  - `DEPENDS_ON`
  - `BLOCKED_BY`
  - `LAST_TOUCHED`
  - `SOURCE_FILE`

### Research questions

1. What graph questions do we actually ask often enough to justify indexing?
2. Which existing memory files are most structured and safest to ingest first?
3. How much provenance is necessary on each node/edge: file path, line, timestamp, message id?
4. Should reminders be first-class nodes or properties on projects/tasks?
5. How should we represent uncertainty extracted from messy Markdown?

### Success criteria

- Schema can represent at least:
  - one requester
  - one project
  - one reminder
  - one group/source
  - one source file
- Schema is small enough to reason about manually.

---

## Phase 2 — Deterministic Ingestion v0

### Objective

Build ingestion that avoids LLM extraction at first. Use deterministic parsing from semi-structured files.

### Sources to ingest first

1. `projects/*/PROJECT_PROGRESS.md`
2. `memory/reminders/reminders.md`
3. `memory/contacts/telegram-6566057320.md`
4. `memory/groups/*.md` only where relevant
5. `projects/PROJECT_REGISTRY.md` if present

### Implementation work

- Add `scripts/ingest_memory.py`.
- Add source adapters:
  - `ProjectProgressAdapter`
  - `ReminderMarkdownAdapter`
  - `ContactMarkdownAdapter`
  - `GroupMarkdownAdapter`
- Add idempotent write behavior.
- Store ingestion run metadata:
  - source file path
  - source mtime/hash
  - ingest timestamp
  - node/edge counts
- Add dry-run mode.

### Research questions

1. Can Grafeo support true upserts, or do we need delete/reinsert by stable key?
2. Should each ingestion run fully rebuild the graph or incrementally update changed files?
3. What is the fastest reliable way to hash source sections for change detection?
4. How do we prevent stale edges when a Markdown section changes or disappears?
5. Do we need a separate `SourceSpan` node/edge for provenance, or are properties enough?

### Success criteria

- Re-running ingestion does not duplicate nodes/edges.
- Dry-run clearly reports what would change.
- At least 3 real current OpenClaw project/reminder facts appear in the graph.

---

## Phase 3 — Query Layer + Useful CLI

### Objective

Make the graph useful to Sean from the shell before integrating into OpenClaw runtime.

### Implementation work

- Add `scripts/query_graph.py`.
- Add named queries:
  - `active-projects`
  - `project-context <slug>`
  - `reminders-for-project <slug>`
  - `people-for-project <slug>`
  - `blocked-items`
  - `recently-touched`
- Output both human-readable text and JSON.
- Add examples to README.

### Research questions

1. Which query patterns are easier in Grafeo than Markdown grep/vector search?
2. What output shape best feeds an assistant context block?
3. How slow/fast are queries with realistic file counts?
4. How should query results rank relevance: recency, edge type, source trust, or frequency?
5. Can we combine Grafeo graph traversal with existing semantic search results cleanly?

### Success criteria

- One command can answer: “What is the current Grafeo project context?”
- Query output includes source files so Sean can verify facts before acting.
- Results are useful enough to beat a manual grep for at least one workflow.

---

## Phase 4 — LLM-Assisted Extraction for Daily Notes

### Objective

Only after deterministic ingestion works, use LLM extraction for messy daily/session notes.

### Implementation work

- Add `scripts/extract_daily_candidates.py`.
- Process daily notes into candidate facts, not direct graph writes.
- Store candidates as JSONL for review.
- Add confidence levels:
  - `explicit`
  - `inferred`
  - `uncertain`
- Only auto-ingest high-confidence facts with source spans.

### Research questions

1. What facts from daily notes are worth graphing versus leaving in text?
2. How much human/agent review is needed before committing extracted facts?
3. What false positives would be dangerous or annoying?
4. Should uncertain facts become graph nodes with `confidence`, or stay in staging files?
5. Can the existing 4C memory pipeline emit structured graph candidates directly?

### Success criteria

- Daily-note extraction produces useful candidates without polluting the graph.
- Graph remains explainable and source-backed.
- No private/sensitive expansion beyond existing memory access assumptions.

---

## Phase 5 — OpenClaw Integration Experiment

### Objective

Use Grafeo as a context assembly helper during assistant runs, without replacing current memory loading.

### Implementation work

- Add a small wrapper command: `grafeo-context <topic|project|person>`.
- Return compact context:
  - relevant nodes
  - top relationships
  - source files
  - open reminders/tasks
- Test manually in a few sessions.
- Consider a lightweight skill or tool wrapper later.

### Research questions

1. Where should graph lookup happen: heartbeat, session bootstrap, skill, or explicit user request?
2. How much graph context is useful before it becomes noise?
3. Should graph query results influence which Markdown files to read?
4. Can this reduce bootstrap bloat by replacing some broad file loading with targeted file selection?
5. How do we avoid leaking private memory in group chats or non-owner contexts?

### Success criteria

- Sean can ask the graph for project context and know which files to read.
- Group-chat privacy boundaries remain intact.
- Graph layer improves recall without increasing response latency too much.

---

## Phase 6 — Operationalization / Maintenance

### Objective

Make ingestion safe, repeatable, and boring if the prototype proves useful.

### Implementation work

- Add scheduled ingestion, likely low-frequency at first.
- Add health check command.
- Add backup/export command.
- Add rebuild-from-source command.
- Add corruption/staleness checks.
- Document restore procedure.

### Research questions

1. Should graph rebuild run after Curate/Compile jobs or independently?
2. How often does graph data need refresh: hourly, daily, on file change?
3. What is the right backup format: Grafeo file copy, JSONL nodes/edges, both?
4. How should schema migrations work?
5. Is standalone Grafeo server worth installing for multi-process access?

### Success criteria

- Graph can be rebuilt from Markdown source at any time.
- No irreplaceable data lives only in Grafeo.
- Failures degrade gracefully back to current Markdown memory.

---

## Implementation Order Recommendation

1. Phase 0 — persistence + API reality check.
2. Phase 1 — schema v0.
3. Phase 2 — deterministic ingestion.
4. Phase 3 — query CLI.
5. Stop and evaluate.
6. Only then consider LLM extraction, OpenClaw integration, or scheduled ingestion.

Do **not** install Docker/Rust or run Grafeo as a server until embedded mode proves useful.

---

## Core Hypothesis

Grafeo is valuable if it helps answer relationship-heavy questions better than Markdown search:

- “What projects are active and why?”
- “Who requested this?”
- “What reminders/tasks are attached?”
- “What files are canonical for this topic?”
- “What is blocked, stale, or recently touched?”

If it only duplicates semantic search, do not operationalize it.
