# Tooling Research — Avoiding Custom Graph Ingestion Plumbing

## Question

What existing tools can supplement Grafeo so we do **not** recreate graph ingestion, entity/relation extraction, provenance, and query plumbing from scratch?

## Short answer

Grafeo is primarily the **graph database engine**. It does not solve OpenClaw-specific ingestion by itself.

To avoid wheel-recreation, the best candidates are:

1. **LlamaIndex PropertyGraphIndex** — best modular ingestion/extraction layer to evaluate first.
2. **Graphiti** — best agent-memory/context-graph product shape, but comes with backend assumptions.
3. **Microsoft GraphRAG** — best full extraction/research pipeline, but heavier and can be expensive.
4. **LightRAG** — best “turnkey graph+vector RAG” candidate, but more RAG-system than OpenClaw memory layer.
5. **Neo4j LLM Graph Builder** — useful reference UI/pipeline, but too Neo4j-specific.
6. **LangChain graph extraction** — useful low-level extraction pieces, less opinionated end-to-end.

## Important architecture principle

Use these tools to avoid custom extraction/query orchestration **before** trying to make Grafeo the storage backend.

A good first evaluation may not use Grafeo at all:

```text
Markdown source files
  → LlamaIndex / GraphRAG / Graphiti extraction
  → inspect generated entities + relationships + provenance
  → only then decide whether Grafeo should store the final graph
```

If an existing tool’s own storage/retrieval is good enough, Grafeo may be unnecessary for the first version.

---

## Candidate 1 — LlamaIndex PropertyGraphIndex

### What it gives us

- Document ingestion via LlamaIndex readers, including Markdown/text loaders.
- Property graph construction from documents.
- Built-in KG extractors:
  - `SimpleLLMPathExtractor` — free-form triples.
  - `ImplicitPathExtractor` — derives graph paths from existing document/node relationships without LLM.
  - `DynamicLLMPathExtractor` — guided entity/relation types.
  - `SchemaLLMPathExtractor` — stricter schema with Pydantic validation.
- Retrieval layer over graph paths.
- Hybrid graph + vector retrieval.
- Provenance/source text inclusion via `include_text=True` and document/node metadata.
- Disk persistence via `SimplePropertyGraphStore`.
- Server graph store integrations:
  - Neo4j
  - Nebula
  - TiDB
  - FalkorDB
- Can combine graph store with an external vector store.

### Why it matters for us

This is the most likely way to avoid building custom ingestion/query scaffolding.

Instead of manually writing:

- chunking
- entity extraction
- relation extraction
- graph path retrieval
- vector + graph blend
- source text return

we can use LlamaIndex and only customize:

- source file selection
- metadata normalization
- allowed entity/relation schema
- optional adapter/export into Grafeo

### Fit with Grafeo

No first-class Grafeo store exists. Options:

1. Use LlamaIndex’s `SimplePropertyGraphStore` first and skip Grafeo.
2. Export LlamaIndex graph nodes/edges into Grafeo after extraction.
3. Later build a custom LlamaIndex `PropertyGraphStore` for Grafeo if the experiment proves worth it.

### Risk

LlamaIndex can become framework-heavy. Keep evaluation tiny.

### Recommendation

**Best first trial.** Use it to ingest a small folder of project Markdown and inspect extracted graph quality.

---

## Candidate 2 — Graphiti / Zep Graphiti

### What it gives us

Graphiti is explicitly designed for **temporal context graphs for AI agents**.

It tracks:

- entities
- relationships/facts
- episodes as provenance/raw source
- temporal validity windows
- learned or prescribed ontology
- hybrid retrieval: semantic + keyword + graph traversal
- incremental updates without complete graph recomputation

Its README frames the exact target shape: evolving memory/context graphs for agents.

### Backend reality

Graphiti core dependencies include Neo4j by default, with optional support in `pyproject.toml` for:

- Kuzu
- FalkorDB
- Neptune/OpenSearch patterns
- sentence-transformers, Voyage, etc.

It is not Grafeo-native.

### Why it matters for us

Graphiti may be the “don’t reinvent agent memory graph” answer more than Grafeo is.

It already has concepts we were about to design:

- episodes/source data
- temporal fact changes
- entity summaries
- provenance
- hybrid retrieval
- custom ontology

### Fit with Grafeo

Potentially poor unless we build a backend adapter. But it may make Grafeo unnecessary if Graphiti + Kuzu/FalkorDB fits better.

### Risk

Could pull us into a larger stack than desired.

### Recommendation

**Research seriously before building our own temporal memory model.** If we want agent memory graphs specifically, Graphiti is the strongest conceptual match.

---

## Candidate 3 — Microsoft GraphRAG

### What it gives us

- CLI pipeline for indexing text.
- LLM extraction of structured data from unstructured text.
- Outputs a conceptual knowledge model as tables/parquet:
  - documents
  - text_units
  - entities
  - relationships
  - communities
  - community_reports
  - covariates
- Query modes:
  - global search
  - local search
  - DRIFT search
- Prompt tuning support.
- Strong research/document corpus orientation.

### Why it matters for us

This could be useful for **book markdowns / research libraries**, not necessarily active operational memory.

For example:

```text
book markdowns → GraphRAG index → entity/relationship/community outputs → query themes and connections
```

### Fit with Grafeo

GraphRAG emits graph-ish artifacts as parquet/tables. We could import those into Grafeo if desired.

But GraphRAG itself is already a retrieval system. Grafeo may not add much unless we want unified OpenClaw graph storage.

### Risk

The docs warn indexing can consume significant LLM resources. It is heavier than we need for reminders/projects.

### Recommendation

**Use for book/research corpora experiments, not first for live memory.**

---

## Candidate 4 — LightRAG

### What it gives us

- Turnkey graph + vector RAG system.
- Document insertion and query.
- Multiple storage backend support has expanded over time.
- Web UI / server options.
- Citation/source attribution support.
- Document deletion with KG regeneration.
- Multimodal extensions via RAG-Anything.

### Why it matters for us

LightRAG may answer the “book markdowns actually getting used over semantic search” problem better than Grafeo.

It is built as a retrieval system, not just a graph DB.

### Fit with Grafeo

No obvious Grafeo-native backend. It can inspire architecture or serve as a separate RAG path.

### Risk

Could duplicate our existing semantic search stack and add operational complexity.

### Recommendation

**Evaluate for book/library RAG, not active memory graph first.**

---

## Candidate 5 — Neo4j LLM Graph Builder

### What it gives us

- Upload files / web / cloud sources.
- LLM extraction into a Neo4j knowledge graph.
- Schema support.
- Graph visualization.
- Chat with graph data.
- Source metadata in responses.
- Many LLM providers.

### Fit with Grafeo

Poor. It requires Neo4j 5.23+ and APOC.

### Recommendation

Use as a reference for UX and pipeline design only. Do not adopt unless we decide Neo4j is acceptable.

---

## Candidate 6 — LangChain graph extraction pieces

### What it gives us

LangChain has graph/document extraction utilities and graph integrations. Its value is as a set of pieces:

- document loaders
- LLM-based graph document extraction
- graph store integrations
- retrieval chains

### Fit with Grafeo

Could be adapted, but likely more custom glue than LlamaIndex PropertyGraphIndex.

### Recommendation

Use only if LlamaIndex is too opinionated or we need isolated extraction components.

---

## What this means for our plan

The original Phase 0–6 plan was too implementation-heavy.

Revised plan should be:

### Track 1 — Tool-first extraction trial

1. Run LlamaIndex PropertyGraphIndex on a tiny project Markdown set.
2. Use `SchemaLLMPathExtractor` or `DynamicLLMPathExtractor` with our candidate entity/relation types.
3. Inspect extracted graph + source provenance.
4. Query through LlamaIndex before touching Grafeo.
5. Decide whether Grafeo is needed as storage.

### Track 2 — Agent-memory product fit trial

1. Run Graphiti against a tiny set of “episodes” from project/reminder updates.
2. Evaluate whether temporal provenance solves more of the problem than Grafeo.
3. If yes, consider Graphiti/Kuzu/FalkorDB rather than Grafeo.

### Track 3 — Book/research corpus trial

1. Test Microsoft GraphRAG or LightRAG on a small book/research folder.
2. Compare against existing semantic search.
3. Use graph outputs to route topic/chapter search only if it materially improves answers.

## Updated recommendation

Do **not** build custom deterministic ingestion first.

Instead:

1. **Try LlamaIndex PropertyGraphIndex as the ingestion/query layer.**
2. Use its in-memory/disk property graph store initially.
3. Only export/adapt to Grafeo if:
   - extraction quality is useful,
   - graph queries are useful,
   - and Grafeo provides a meaningful operational advantage.

For book markdowns, evaluate **GraphRAG or LightRAG**, not Grafeo directly.

Grafeo should be treated as a possible **storage engine**, not the primary ingestion framework.
