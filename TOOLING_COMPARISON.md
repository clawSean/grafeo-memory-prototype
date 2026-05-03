# Graph Memory Tooling — Detailed Comparison

*Last updated: 2026-05-03. All facts sourced directly from official docs and pyproject.toml files.*

---

## Context: Our Current Memory System

Before comparing tools, here is what we already have and must not duplicate:

| Layer | What it does | Where it lives |
|---|---|---|
| Markdown memory files | Source of truth for all episodic/semantic memory | `workspace/memory/`, `workspace/knowledge/` |
| 4C pipeline (Collect/Curate/Compile/Calibrate) | Extracts, routes, and consolidates memory from sessions | `memory/.system/` cron jobs |
| ChromaDB vector search | Semantic similarity over Markdown knowledge files | `skills/knowledge-search/` |
| Grafeo (candidate) | Graph index/cache over the above | `projects/clawSean/grafeo-memory-prototype/` |

The question for each tool below: **does it supplement a gap, or does it overlap/duplicate what we already have?**

---

## 1. LlamaIndex PropertyGraphIndex

### What it is
A graph construction and query layer that sits on top of documents. Given a set of files, it runs extractors to pull entity/relationship triples and builds a property graph that can then be queried by semantic similarity, graph traversal, or Cypher.

### How it works
1. Load documents via LlamaIndex readers (text, Markdown, PDF, etc.)
2. Run one or more KG extractors per document chunk:
   - `ImplicitPathExtractor` — no LLM; uses existing LlamaIndex node relationships only
   - `SimpleLLMPathExtractor` — free-form entity/relation triples via LLM
   - `DynamicLLMPathExtractor` — guided entity/relation types, not strict
   - `SchemaLLMPathExtractor` — strict Pydantic schema with validation
3. Store the graph in a property graph store
4. Query via: `LLMSynonymRetriever`, `VectorContextRetriever`, `TextToCypherRetriever`, `CypherTemplateRetriever`

### Hard requirements
- Python 3.10+
- `pip install llama-index-core`
- LLM API (OpenAI, Anthropic, Ollama — all supported) — **only needed for LLM-based extractors**
- Embedding model — **only needed for VectorContextRetriever**
- No graph DB server required if using `SimplePropertyGraphStore`

### Storage options
| Store | In-Memory | Disk Persist | Server Required |
|---|---|---|---|
| `SimplePropertyGraphStore` | ✅ | ✅ (JSON to disk) | ❌ |
| `Neo4jPropertyGraphStore` | ❌ | ✅ | ✅ |
| `NebulaPropertyGraphStore` | ❌ | ✅ | ✅ |
| `TiDBPropertyGraphStore` | ❌ | ✅ | ✅ |
| `FalkorDBPropertyGraphStore` | ❌ | ✅ | ✅ |

### Cost
- **Software:** Free, open-source (MIT)
- **LLM API cost:** Per document chunk per extraction pass. For our Markdown memory (hundreds of files, manageable sizes), this is a one-time indexing cost unless files change.
- **No hosting cost** in embedded/disk mode
- **Hardware:** Runs fine on our 2vCPU/8GB VPS with no additional services

### OpenClaw environment applicability
✅ **High — best first trial candidate**

- No server dependencies in embedded mode
- Works directly with Markdown files via `SimpleDirectoryReader`
- Schema-guided extractors fit our Person/Project/Reminder/Group schema
- `ImplicitPathExtractor` requires zero LLM calls — fast and free to run
- Source text provenance (`include_text=True`) available out of the box
- Disk persistence means graph survives between sessions

### Supplemental vs overlapping
| Our system | LlamaIndex PGI | Verdict |
|---|---|---|
| ChromaDB semantic search | VectorContextRetriever adds vector search on top of graph | **Partially overlapping** — but PGI adds relationship traversal on top of vectors, which ChromaDB can't do |
| 4C pipeline extraction | LLM extractors could generate graph candidates | **Supplemental** — 4C routes to Markdown; PGI would route to a queryable graph |
| Manual Markdown grep | Graph traversal queries | **Supplemental** — PGI answers "what's related to X" without grep |

**Key gap it fills:** Relationship traversal. "What projects depend on X?" "Who is associated with this reminder?" ChromaDB can't answer these. LlamaIndex PGI can.

---

## 2. Graphiti (getzep/graphiti)

### What it is
A temporal context graph framework for AI agents, from the team behind Zep. Designed specifically to track **how facts change over time** — not static document analysis. Every fact has a validity window (when it became true, when it was superseded). Raw data episodes are stored as provenance for all extracted facts.

### How it works
1. Feed in "episodes" — chat messages, JSON payloads, or text blocks
2. LLM extracts entities and relationships from each episode
3. Each relationship gets temporal metadata (valid_from, valid_until)
4. Changes to existing facts invalidate old edges and create new ones
5. Query: semantic + BM25 full-text + graph traversal, optionally centered on a node

### Hard requirements
- Python 3.10+
- **Neo4j 5.26+ OR FalkorDB 1.1.2+** — not optional, hardcoded dependency
- OpenAI API key by default (supports Anthropic, Groq, Google Gemini, Ollama as alternatives)
- `pip install graphiti-core`
- Optional extras: `graphiti-core[kuzu]`, `graphiti-core[falkordb]`, `graphiti-core[anthropic]`

### Storage options
Only graph databases — no in-memory/disk JSON mode like LlamaIndex:
- **Neo4j** (default) — requires running Neo4j server (free: Neo4j Desktop or AuraDB free tier)
- **FalkorDB** — requires running FalkorDB server
- **Kuzu** — embedded graph DB, can run in-process without a server ✅
- **AWS Neptune** — cloud only

**Kuzu is the key option for us.** It's an embedded graph DB (like SQLite for graphs) that runs in-process. No Neo4j server needed.

### Cost
- **Graphiti-core library:** Free, open-source (Apache 2.0)
- **Zep managed platform** (if you want hosted graphs): $125/month (50K credits), free tier at 1K credits/month
- **LLM API cost for ingestion:** Every episode ingestion makes LLM calls for entity/relation extraction. Higher than LlamaIndex because Graphiti is designed for continuous, real-time updates.
- **Neo4j Desktop:** Free locally. Neo4j AuraDB free tier available.
- **FalkorDB:** Docker image, free. On our VPS: Docker not installed.
- **Kuzu:** Embedded, free, no server — best cost option for us.
- **Hardware:** Neo4j server typically needs 2GB+ RAM dedicated. Kuzu embedded adds minimal overhead.

### OpenClaw environment applicability
⚠️ **Conditional — strong conceptual fit, but backend blocks us**

- Conceptually the **strongest match** for OpenClaw's memory model: temporal, agent-centric, episodic
- The "episode" concept maps directly to our session logs and daily memory updates
- Temporal fact invalidation would handle "JPop changed project status from X to Y" correctly
- **Blocker:** Kuzu is the only embedded option. FalkorDB and Neo4j require Docker or a server, neither of which is installed.
- If Kuzu works with Graphiti on our VPS: green light
- If not: requires Docker install or external Neo4j, which we said we'd avoid

### Supplemental vs overlapping
| Our system | Graphiti | Verdict |
|---|---|---|
| 4C Collect/Curate pipeline | Graphiti episodes replace or parallel the collection step | **Overlapping** in scope — both extract from sessions |
| ChromaDB semantic search | Graphiti hybrid search (semantic + BM25 + graph) | **Overlapping** — but Graphiti adds temporal dimension and graph traversal |
| Daily Markdown memory files | Graphiti episodes as provenance | **Supplemental** — episodes trace back to source; Markdown stays as human-readable |
| Static MEMORY.md | Graphiti evolving entity summaries | **Supplemental** — Graphiti would auto-update entity summaries as facts change |

**Key gap it fills:** Temporal fact tracking. "When did JPop's project status change?" "What did we know about X before May 3?" None of our current tools answer that.

---

## 3. Microsoft GraphRAG

### What it is
A batch pipeline for indexing a **static document corpus** into a hierarchical knowledge graph. Designed for deep reasoning over large private document collections. Not designed for agent memory or real-time updates.

### How it works
1. Slice documents into TextUnits
2. LLM extracts all entities, relationships, and key claims from each TextUnit
3. Hierarchical clustering via Leiden algorithm into communities
4. Generate community summaries bottom-up using LLM
5. At query time: use community summaries (global) or entity traversal (local) to augment LLM context

### Hard requirements
- Python 3.11–3.13 (**not 3.10**, our host has 3.12 ✅)
- Heavy dependency set: `spacy`, `pandas`, `pyarrow`, `networkx`, `nltk`, `graspologic-native`, `azure-identity`, `azure-search-documents`, `azure-storage-blob`
- Azure packages are **core dependencies** (not optional) — though can be configured to use local/other LLMs
- OpenAI API (default) or Azure OpenAI — other LLMs possible but less documented
- `pip install graphrag` (v3.0.9 current)

### Cost
⚠️ **This is the most expensive one.**

The GraphRAG docs explicitly warn:
> *"GraphRAG indexing can be an expensive operation. We strongly recommend starting with the tutorial dataset until you understand how the system works."*

Why:
- Every TextUnit requires: entity extraction LLM call + relationship extraction + claims extraction
- Every community requires: summarization LLM call
- For a corpus of 100 Markdown files, you could easily burn 500–1000+ LLM calls on initial indexing
- Re-indexing when files change runs the pipeline again
- Outputs are parquet files — not a live queryable graph

**Estimated LLM cost for our workspace (rough):** If ~200 memory/knowledge Markdown files at ~500 tokens avg = 100K tokens for extraction pass alone. At GPT-4o pricing ($5/$15 per 1M), that's maybe $1-2 per full re-index. Small but non-trivial if run frequently.

### Storage
- Outputs: parquet files on disk
- No graph DB server required
- Query engine reads from parquet at query time

### OpenClaw environment applicability
🔴 **Low for active memory — viable for static research/book library**

- Our active memory is **not static** — it changes daily. GraphRAG is not designed for incremental updates.
- Heavy Azure dependencies signal it's built for enterprise cloud use, not embedded VPS agents
- Query latency: "seconds to tens of seconds" (per Graphiti's comparison table) — too slow for assistant context assembly
- Python 3.11+ requirement is met (we have 3.12)
- No server required
- **Best use case for us:** One-time or monthly index of `knowledge/library/` (book Markdowns, research papers) where change rate is low

### Supplemental vs overlapping
| Our system | GraphRAG | Verdict |
|---|---|---|
| ChromaDB semantic search | GraphRAG global/local/DRIFT search | **Overlapping + better** — for static corpora GraphRAG answers "themes" and "connections" questions that semantic search misses |
| 4C memory pipeline | GraphRAG indexing | **Overlapping** — both extract from text, but GraphRAG is batch-only |
| Active memory (MEMORY.md, reminders) | Not applicable | **Not applicable** — GraphRAG should not touch live memory |

**Key gap it fills:** "Holistic understanding" queries over large document sets. "What are all the themes across these 50 research notes?" ChromaDB can't do that. GraphRAG can.

---

## 4. LightRAG

### What it is
A graph+vector RAG system designed for fast, simple document retrieval with both semantic and structural understanding. More opinionated and more complete than LlamaIndex PGI — it handles the full pipeline from doc ingestion to serving a RAG API. Has a web UI.

### How it works
1. Insert documents (text, Markdown, PDF via RAG-Anything)
2. LLM performs entity-relationship extraction on chunks
3. Stores in **four storage backends simultaneously**: KV store, vector store, graph store, document store
4. Query modes: naive, local, global, hybrid, mix
5. Reranker support for improved relevance

### Hard requirements
- Python (no strict version pinned, `lightrag-hku` package — likely 3.9+)
- LLM: **recommends 32B+ parameter model**, 32K–64K context window
  - Smaller models work but quality drops significantly on extraction
  - Not recommended to use reasoning models during indexing stage
- Embedding model: required (e.g., `BAAI/bge-m3`, `text-embedding-3-large`)
- Reranker: optional but strongly recommended
- `pip install lightrag-hku` or `pip install "lightrag-hku[api]"` for server mode

### Storage options
| Backend | Status | Notes |
|---|---|---|
| In-memory (default) | ✅ built-in | No persistence across restarts |
| JSON/file | ✅ built-in | Simple disk persistence |
| Neo4j | ✅ | Server required |
| PostgreSQL | ✅ | Server required |
| MongoDB | ✅ | Server required |
| OpenSearch | ✅ (2026.03) | Server required |

The **file-based backend runs entirely without a server** on our VPS. This is the relevant path for us.

### Cost
- **Software:** Free, open-source (MIT)
- **LLM API cost:** High if using OpenAI/Anthropic. Extraction requires strong models. If we route through Venice/local Ollama models, cost drops significantly — but quality may drop too.
- **Embedding cost:** If using API-based embeddings, ongoing cost per document chunk. Ollama-based embeddings (e.g., `nomic-embed-text`) are free.
- **Hardware:** Runs on our VPS in file mode; server mode (web UI) adds ~200–500MB RAM overhead
- **LightRAG's own note:** "LLM demands are significantly higher than traditional RAG" — their recommended 32B model matters for extraction quality

### OpenClaw environment applicability
⚠️ **Moderate — best for document library RAG, not active memory**

- The "make book Markdowns actually useful" problem: **LightRAG is the strongest answer**
- File-based storage runs on our VPS with no extra services
- Web UI is a bonus if we ever want to explore the knowledge graph visually
- **The 32B LLM recommendation is a real constraint.** We'd need to use Venice/NVIDIA models for extraction runs, not our cheap/fast models.
- Embedding model must be chosen once and not changed without rebuilding the index
- **Not suited for active agent memory:** no temporal tracking, no episodic provenance

### Supplemental vs overlapping
| Our system | LightRAG | Verdict |
|---|---|---|
| ChromaDB semantic search | LightRAG hybrid (local+global) search | **Overlapping but deeper** — LightRAG adds global concept queries and entity structure |
| `knowledge/library/` book Markdowns | LightRAG document indexing | **Supplemental** — fills the gap where semantic search returns chunks but misses structure |
| Active MEMORY.md / daily files | Not applicable | **Not a fit** — LightRAG is not designed for live episodic memory |

**Key gap it fills:** Making knowledge library content queryable by concept and relationship, not just similarity. "What books discuss systems design?" → semantic. "What themes connect these books?" → LightRAG's global mode.

---

## 5. Neo4j LLM Graph Builder

### What it is
A full-stack application (React frontend + FastAPI backend) that ingests multi-format sources into a Neo4j knowledge graph. Upload PDFs, docs, web pages, YouTube videos. Choose an LLM. Get a queryable graph + chat interface.

### Hard requirements
- Python 3.12+
- **Neo4j 5.23+ with APOC plugin installed** — non-negotiable hard dependency
- Neo4j Aura (cloud) or Neo4j Desktop (local) — both free tiers exist
- React frontend (built separately or via Docker)
- FastAPI backend

### Cost
- **Software:** Free, open-source
- **Neo4j:** Free tier via AuraDB (cloud) or Neo4j Desktop (local, requires a machine running it)
- **LLM costs:** Per extraction pass
- **Hardware:** Neo4j server needs dedicated memory (1–4GB+ recommended). We don't have Docker and our VPS RAM is limited.

### OpenClaw environment applicability
🔴 **Low — infrastructure too heavy for our VPS**

- Requires Neo4j server: not installed, Docker not available, RAM budget is tight
- Full-stack app with React frontend is overkill for an agent-side memory layer
- Useful as a **reference design** for graph schema and extraction pipeline ideas
- Not worth pursuing on this VPS without explicit "install Neo4j" decision

### Supplemental vs overlapping
Moot until Neo4j is installed. Skip for now.

---

## 6. LangChain Graph Extraction Components

### What it is
Not a complete system — a collection of building blocks within the LangChain ecosystem:
- `LLMGraphTransformer`: converts text into `GraphDocument` objects (entity/relation triples) using a configurable LLM and optional schema (`allowed_nodes`, `allowed_relationships`)
- Graph store integrations: Neo4j, Memgraph, ArangoDB, Nebula, etc.
- Pipeline components that can be composed with retrievers

### Hard requirements
- Python 3.9+
- `pip install langchain langchain-experimental langchain-community`
- LLM API (any provider LangChain supports — very broad)
- Graph DB for storage: Neo4j, Memgraph, etc. (no embedded/file mode)

### Cost
- **Software:** Free, open-source (MIT)
- **LLM cost:** Per extraction call
- **Hardware:** Library only — storage depends on connected graph DB

### OpenClaw environment applicability
⚠️ **Low standalone, useful as glue layer**

- No built-in file-backed graph store — you'd still need to wire in a DB or Grafeo
- Most useful if we want **extraction-only** and are rolling our own storage
- `LLMGraphTransformer` is arguably the most flexible way to extract graph triples and output them wherever we want
- If we build a Grafeo ingestion script, LangChain's `LLMGraphTransformer` is the least opinionated extraction pipeline to wire in
- More plumbing than product

### Supplemental vs overlapping
| Our system | LangChain graph | Verdict |
|---|---|---|
| Custom Grafeo ingestion (planned) | LLMGraphTransformer as extraction layer | **Supplemental** — replaces the custom LLM extraction piece we'd otherwise build |
| LlamaIndex PGI extractors | Similar functionality | **Overlapping with LlamaIndex** — less opinionated but less integrated |

**Key gap it fills:** Lightweight extraction building block if we go fully custom. Not a complete solution on its own.

---

## Summary Table

| Tool | OpenClaw Fit | Gap It Fills | Overlaps With | Server Required | LLM Required | License | Est. Cost |
|---|---|---|---|---|---|---|---|
| **LlamaIndex PGI** | ✅ High | Relationship queries over Markdown files | Partially ChromaDB (adds graph traversal on top) | ❌ None (embedded) | For LLM extractors only | MIT | LLM API for indexing only |
| **Graphiti** | ⚠️ Conditional | Temporal fact tracking, agent episodic memory | Partially 4C pipeline, ChromaDB | Kuzu (embedded) or Neo4j/FalkorDB | ✅ Yes (OpenAI/Anthropic/Ollama) | Apache 2.0 | LLM API costs; Zep hosted $125/mo optional |
| **GraphRAG** | 🔴 Low (active), ✅ Static corpora | Holistic queries over large static doc sets | ChromaDB (different query depth) | ❌ None (parquet files) | ✅ Yes (expensive) | MIT | High LLM indexing cost |
| **LightRAG** | ⚠️ Moderate | Book/library knowledge graph RAG | ChromaDB (better for doc libraries) | ❌ None (file mode) | ✅ Yes (needs 32B+ for quality) | MIT | Strong LLM for extraction |
| **Neo4j LLM Graph Builder** | 🔴 Low | Reference design only | N/A | ✅ Neo4j 5.23+ required | ✅ Yes | Apache 2.0 | Free + LLM |
| **LangChain graph** | ⚠️ Low standalone | Extraction glue layer | LlamaIndex extractors | Depends on storage | ✅ Yes | MIT | LLM API only |

---

## Recommendation by Use Case

### For active OpenClaw agent memory (people, projects, reminders, goals)
**→ LlamaIndex PropertyGraphIndex** with `SimplePropertyGraphStore` (disk-backed JSON)
- No server, no Docker, no Rust
- Works on our VPS today
- Schema-guided extraction with `SchemaLLMPathExtractor`
- Graph + vector retrieval
- One-time indexing cost per file; re-index changed files only

### For temporal agent memory (facts that change, "what did we know when")
**→ Graphiti + Kuzu** (if Kuzu embedded backend works without server)
- Strongest conceptual fit for evolving agent memory
- Need to verify: `pip install graphiti-core[kuzu]` on our VPS + Kuzu embedded mode
- If Kuzu works in-process: no Docker needed
- If not: park this until we decide on a graph DB server

### For making book/research Markdowns actually queryable
**→ LightRAG** (file-backed, no server)
- Run indexing once per book/research batch
- Use Venice/NVIDIA for extraction passes (free credits)
- Query with hybrid/global mode
- Do NOT use for live memory — wrong tool for that job

### For one-time holistic analysis of a specific document set
**→ GraphRAG**
- Run once over a corpus to get community summaries and entity maps
- Too heavy and too expensive for ongoing live memory

### Custom plumbing glue
**→ LangChain LLMGraphTransformer** only if rolling a fully custom pipeline
- Otherwise let LlamaIndex or LightRAG handle extraction

---

## What These Tools Do NOT Overlap With

These things in our current system are safe from duplication:
- **Telegram/messaging layer** — not touched by any of these
- **OpenClaw cron/heartbeat system** — not touched
- **SOUL.md/IDENTITY.md/USER.md persona files** — not touched
- **Daily memory collection (Collect step)** — human-readable logs still needed
- **Curate/Compile/Calibrate pipelines** — graph tools are additive, not replacements
- **Markdown source files** — all tools treat these as input, not replacement

The graph layer is always additive. It answers **relationship and traversal questions** that Markdown grep and vector search fundamentally cannot.
