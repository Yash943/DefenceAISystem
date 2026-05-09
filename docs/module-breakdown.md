# GICAP — Module Breakdown

## 1. Purpose

This document defines the production module breakdown for GICAP — the Geopolitical Intelligence & Conflict Analysis Platform. It specifies what each module owns, what it should avoid owning, how modules communicate, and which technologies power each component.

The design maintains strict separation between:

- data collection and processing
- knowledge storage and reasoning
- agent-specific analytical logic
- orchestration and workflow management
- presentation and reporting

---

## 2. Repository Layout

```text
gicap/
├── docs/                          # Architecture, module breakdown, roadmap
├── core/                          # Shared utilities and base classes
│   ├── config/                    # Configuration management
│   ├── schemas/                   # Pydantic models, shared data contracts
│   ├── events/                    # Event bus abstractions
│   ├── logging/                   # Structured logging utilities
│   └── security/                  # Auth, encryption, audit helpers
├── ingestion/                     # Data Ingestion Agent
│   ├── sources/                   # Source-specific adapters
│   │   ├── news_feeds/            # Reuters, AP, AFP, etc.
│   │   ├── conflict_databases/    # GDELT, ACLED
│   │   ├── government_records/    # UN, NATO, official statements
│   │   ├── social_media/          # X/Twitter, Telegram
│   │   ├── osint_tools/           # SpiderFoot integration
│   │   └── satellite/             # Geospatial metadata
│   ├── processors/                # Deduplication, normalization
│   └── tests/
├── nlp/                           # NLP Processing Pipeline
│   ├── ner/                       # Named Entity Recognition
│   ├── relation_extraction/       # Relationship extraction from text
│   ├── sentiment/                 # Sentiment and rhetoric analysis
│   ├── event_detection/           # Event classification and detection
│   ├── translation/               # Multi-language translation
│   ├── summarization/             # Text summarization
│   └── tests/
├── knowledge/                     # Knowledge Graph & Vector Store
│   ├── graph/                     # Neo4j client, schema, queries
│   ├── vector_store/              # Embedding storage and retrieval
│   ├── temporal/                  # Time-series data management
│   ├── rag/                       # Retrieval-Augmented Generation engine
│   └── tests/
├── agents/                        # The Nine Core Agents
│   ├── base/                      # BaseAgent class, shared agent infra
│   ├── ingestion_agent/           # Data Ingestion Agent logic
│   ├── entity_agent/              # Entity Resolution Agent
│   ├── behavioral_agent/          # Behavioral Analysis Agent
│   ├── relationship_agent/        # Relationship Mapping Agent
│   ├── context_agent/             # Geopolitical Context Agent
│   ├── impact_agent/              # Impact Assessment Agent
│   ├── prediction_agent/          # Prediction Agent
│   ├── scenario_agent/            # Scenario Generation Agent
│   ├── synthesis_agent/           # Synthesis & Reporting Agent
│   └── tests/
├── orchestrator/                  # Workflow & Agent Coordination
│   ├── coordinator/               # Agent lifecycle management
│   ├── workflows/                 # Pipeline definitions
│   ├── task_queue/                # Task distribution and tracking
│   └── tests/
├── api/                           # REST/GraphQL API Layer
│   ├── routes/                    # Endpoint definitions
│   ├── middleware/                # Auth, rate limiting, logging
│   ├── websocket/                 # Real-time alert subscriptions
│   └── tests/
├── dashboard/                     # Frontend (React/Next.js)
│   ├── components/                # UI components
│   ├── pages/                     # Page views
│   ├── stores/                    # State management
│   └── public/                    # Static assets
├── reports/                       # Report Generation
│   ├── templates/                 # Intelligence report templates
│   ├── generators/                # PDF/HTML report builders
│   └── tests/
├── data/                          # Data assets
│   ├── schemas/                   # JSON Schema / Protobuf definitions
│   ├── seed_data/                 # Initial knowledge graph data
│   ├── country_profiles/          # Baseline country data
│   └── leader_profiles/           # Baseline leader data
├── infrastructure/                # DevOps & Deployment
│   ├── docker/                    # Dockerfiles
│   ├── k8s/                       # Kubernetes manifests
│   ├── terraform/                 # Infrastructure as Code
│   └── ci/                        # CI/CD pipeline configs
├── scripts/                       # Utility scripts
├── tests/                         # Integration & E2E tests
│   ├── integration/
│   ├── e2e/
│   └── fixtures/
├── pyproject.toml
├── Makefile
└── README.md
```

---

## 3. Module Specifications

### 3.1 `core/` — Shared Foundation

**Primary responsibility:** Provide base utilities, configuration management, and shared contracts used by all other modules.

**Contains:**

- configuration loading and validation (`core/config/`)
- Pydantic data models shared across agents (`core/schemas/`)
- event bus abstraction — publish/subscribe interface (`core/events/`)
- structured logging with correlation IDs (`core/logging/`)
- security utilities — token validation, encryption helpers, audit trail (`core/security/`)

**Key classes:**

- `AppConfig` — centralized, validated configuration
- `EventBus` — abstract interface for agent-to-agent messaging
- `AuditLogger` — immutable record of all system actions
- `BaseSchema` — parent class for all data contracts

**Should NOT contain:**

- agent-specific logic
- database connection management (belongs in `knowledge/`)
- API route definitions

---

### 3.2 `ingestion/` — Data Ingestion Module

**Primary responsibility:** Collect, normalize, and deduplicate data from all OSINT sources.

**Contains:**

Source-specific adapters for:

| Adapter | Sources | Protocol |
|---------|---------|----------|
| `news_feeds/` | Reuters, AP, AFP, BBC, Al Jazeera, TASS, Xinhua | RSS, REST API |
| `conflict_databases/` | GDELT, ACLED, Uppsala Conflict Data | REST API, bulk download |
| `government_records/` | UN Digital Library, NATO Newsroom, EU Council, national gov press offices | Web scraping, RSS, API |
| `social_media/` | X/Twitter, Telegram public channels, Reddit | API, streaming |
| `osint_tools/` | SpiderFoot, Shodan, Maltego (CLI bridge) | CLI, REST API |
| `satellite/` | Sentinel Hub, Planet metadata, NASA FIRMS (fire data) | REST API |

**Key classes:**

- `SourceAdapter` — base class for all source integrations
- `RawEvent` — normalized event record with source metadata
- `Deduplicator` — cross-source duplicate detection using content hashing and semantic similarity
- `SeverityClassifier` — preliminary event severity scoring

**Should NOT contain:**

- NLP processing (belongs in `nlp/`)
- entity resolution (belongs in `agents/entity_agent/`)
- knowledge graph writes (belongs in `knowledge/`)

---

### 3.3 `nlp/` — Natural Language Processing Pipeline

**Primary responsibility:** Transform raw text into structured, machine-readable facts.

**Contains:**

| Sub-module | Responsibility | Key Models |
|------------|---------------|------------|
| `ner/` | Named Entity Recognition | spaCy, custom fine-tuned transformers |
| `relation_extraction/` | Extract relationships from text | Fine-tuned LLM, dependency parsing |
| `sentiment/` | Analyze rhetoric, tone, hostility | Transformer classifiers |
| `event_detection/` | Classify event types (military, diplomatic, economic) | Multi-label classifiers |
| `translation/` | Multi-language to English | Helsinki-NLP models, Google Translate API |
| `summarization/` | Condense long documents | Extractive + abstractive summarization |

**Key classes:**

- `NLPPipeline` — orchestrates the full processing chain
- `ExtractedEntity` — NER output with position, type, confidence
- `ExtractedRelation` — subject-predicate-object triples with provenance
- `ProcessedDocument` — fully annotated document ready for knowledge graph ingestion

**Should NOT contain:**

- data collection logic
- knowledge graph management
- agent orchestration

---

### 3.4 `knowledge/` — Knowledge Graph & Storage

**Primary responsibility:** Maintain the persistent knowledge graph, vector store, and temporal data that all agents rely on.

**Contains:**

| Sub-module | Technology | Purpose |
|------------|-----------|---------|
| `graph/` | Neo4j (Community/Enterprise) | Entity-relationship storage, traversal queries |
| `vector_store/` | ChromaDB / Pgvector / Qdrant | Semantic search over documents and embeddings |
| `temporal/` | TimescaleDB / InfluxDB | Time-series event data, trend analysis |
| `rag/` | LangChain RAG pipeline | Retrieval-Augmented Generation for contextual queries |

**Key classes:**

- `GraphClient` — Neo4j connection manager with query builder
- `VectorIndex` — embedding storage and similarity search
- `TemporalStore` — time-stamped event storage and windowed queries
- `RAGEngine` — retrieval + generation pipeline for agent queries
- `ProvenanceTracker` — links every graph node/edge to its source evidence

**Should NOT contain:**

- raw data collection
- report formatting
- agent decision logic

---

### 3.5 `agents/` — The Nine Core Agents

Each agent is a self-contained analytical module. All agents inherit from `BaseAgent`.

#### `agents/base/`

**Contains:**

- `BaseAgent` — abstract class with lifecycle methods: `initialize()`, `execute()`, `validate_output()`, `shutdown()`
- `AgentContext` — per-incident shared context (entities found, relationships mapped, etc.)
- `AgentResult` — standardized output wrapper with confidence scores and provenance
- `AgentMetrics` — performance and accuracy tracking

#### `agents/ingestion_agent/`

**Owns:** Event detection, source monitoring, severity scoring.
**Reads from:** OSINT source adapters.
**Writes to:** Event bus (new incident notifications), Knowledge graph (raw events).

#### `agents/entity_agent/`

**Owns:** Entity extraction, disambiguation, canonical linking, alias resolution.
**Reads from:** NLP pipeline outputs, knowledge graph (existing entities).
**Writes to:** Knowledge graph (new/updated entity nodes).

#### `agents/behavioral_agent/`

**Owns:** Leader profiling, decision pattern analysis, rhetoric assessment.
**Reads from:** Knowledge graph (person nodes, historical decisions), RAG engine (speeches, policy documents).
**Writes to:** Knowledge graph (behavioral profile nodes, pattern edges).

**Key analytical capabilities:**

- tenure analysis — what decisions has this leader made across their entire career?
- meeting pattern analysis — who do they meet with, how often, and what follows?
- rhetoric-to-action gap — do their public statements match their actual policies?
- corporate and financial tie mapping — which businesses and financial interests influence them?
- internal pressure assessment — elections, protests, party dynamics affecting decisions

#### `agents/relationship_agent/`

**Owns:** Alliance mapping, dependency analysis, hidden connection discovery.
**Reads from:** Knowledge graph (all entity nodes), SpiderFoot outputs, corporate registries.
**Writes to:** Knowledge graph (relationship edges with metadata).

**Key analytical capabilities:**

- direct political alliances (NATO, bilateral pacts)
- economic dependencies (trade balances, energy supply chains)
- corporate and financial ties (arms deals, sovereign wealth fund investments)
- personal networks (advisor circles, university connections, family ties)
- indirect/hidden connections (shell companies, intermediaries, lobbying networks)

#### `agents/context_agent/`

**Owns:** Historical precedent retrieval, structural analysis, geopolitical context.
**Reads from:** Knowledge graph (historical events), RAG engine (academic papers, think-tank reports).
**Writes to:** Knowledge graph (context nodes, SIMILAR_TO edges between events).

#### `agents/impact_agent/`

**Owns:** Multi-dimensional impact assessment for all parties.
**Reads from:** Knowledge graph (entities, relationships, event data).
**Writes to:** Knowledge graph (impact assessment nodes).

**Impact dimensions analyzed:**

| Dimension | Metrics |
|-----------|---------|
| Military | Force degradation, territorial changes, readiness shifts |
| Economic | GDP impact, trade disruption, sanctions costs, market effects |
| Humanitarian | Refugee flows, civilian casualties, infrastructure damage |
| Political | Domestic approval shifts, alliance credibility, diplomatic isolation |
| Informational | Narrative control, media influence, disinformation exposure |

#### `agents/prediction_agent/`

**Owns:** Forecasting next actions for each involved actor.
**Reads from:** All other agent outputs via knowledge graph.
**Writes to:** Knowledge graph (prediction nodes with probability distributions).

**Models used:**

- game theory (Nash equilibrium, signaling games, deterrence models)
- behavioral pattern matching (what did this leader do in similar situations?)
- constraint analysis (military capability, economic reserves, alliance obligations)
- escalation ladder modeling
- LLM-powered reasoning with structured prompts

#### `agents/scenario_agent/`

**Owns:** What-if scenario generation and stress testing.
**Reads from:** Prediction agent outputs, knowledge graph.
**Writes to:** Knowledge graph (scenario tree nodes).

#### `agents/synthesis_agent/`

**Owns:** Merging all agent outputs into coherent intelligence products.
**Reads from:** All agent outputs via knowledge graph.
**Writes to:** Report generation module, alert system.

---

### 3.6 `orchestrator/` — Workflow Engine

**Primary responsibility:** Coordinate agent execution, manage workflows, handle failures.

**Contains:**

- `AgentCoordinator` — decides which agents to activate and in what order
- `WorkflowEngine` — defines and executes analysis pipelines
- `TaskQueue` — distributes work items to agent instances (backed by Celery/Redis or custom)
- `IncidentTracker` — manages the lifecycle of each incident under analysis
- `RetryPolicy` — bounded retry logic with exponential backoff

**Key workflows:**

| Workflow | Trigger | Agents Activated | SLA |
|----------|---------|-----------------|-----|
| Full Analysis | New CRITICAL incident | All 9 agents | < 30 min |
| Update Analysis | Escalation of existing incident | Impact, Prediction, Scenario, Synthesis | < 15 min |
| Profile Refresh | Scheduled / on-demand | Entity, Behavioral, Relationship | < 1 hour |
| Background Monitoring | Continuous | Ingestion, Entity | Always running |

**Should NOT contain:**

- agent-specific analytical logic
- knowledge graph schema definitions
- API endpoint definitions

---

### 3.7 `api/` — API Layer

**Primary responsibility:** Expose GICAP capabilities to external consumers and the frontend dashboard.

**Contains:**

- REST API endpoints (FastAPI)
- GraphQL endpoint for knowledge graph queries (Strawberry/Ariadne)
- WebSocket server for real-time alert streaming
- Authentication and authorization middleware
- Rate limiting and request logging

**Key endpoints:**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/incidents` | GET/POST | List incidents, trigger manual analysis |
| `/api/incidents/{id}/report` | GET | Retrieve generated intelligence report |
| `/api/entities/{id}` | GET | Retrieve entity profile |
| `/api/entities/{id}/relationships` | GET | Retrieve entity relationship map |
| `/api/predictions/{incident_id}` | GET | Retrieve predictions for an incident |
| `/api/scenarios/{incident_id}` | GET | Retrieve scenario trees |
| `/api/graph/query` | POST | Execute knowledge graph queries |
| `/api/alerts/subscribe` | WS | Real-time alert stream |
| `/api/reports/{id}/download` | GET | Download formatted report (PDF/HTML) |

---

### 3.8 `dashboard/` — Frontend

**Primary responsibility:** Provide an interactive interface for analysts to explore data, review intelligence, and manage the system.

**Contains:**

- Interactive knowledge graph visualization (force-directed graph using D3.js / Cytoscape.js)
- Geospatial event map (Mapbox GL / Leaflet)
- Timeline view of events and predictions
- Entity profile cards with behavioral analysis summaries
- Scenario tree explorer
- Real-time alert feed
- Report viewer and download interface

**Technology:** React 18+ / Next.js with TypeScript

---

### 3.9 `reports/` — Report Generation

**Primary responsibility:** Generate formatted intelligence products from agent outputs.

**Contains:**

- Report templates (Jinja2) for different report types:
  - Situation Report (SITREP)
  - Actor Profile Brief
  - Impact Assessment Summary
  - Prediction & Scenario Brief
  - Full Intelligence Estimate
- PDF generator (WeasyPrint / ReportLab)
- HTML report generator
- Executive summary auto-generator (LLM-powered)

---

## 4. Module Communication Rules

### 4.1 Allowed Communication Paths

```
ingestion/ ──→ nlp/ ──→ knowledge/ ←──→ agents/*
                                            │
                                            ▼
                          orchestrator/ ──→ reports/
                                            │
                                            ▼
                               api/ ──→ dashboard/
```

### 4.2 Forbidden Dependencies

| Module | Must NOT depend on |
|--------|--------------------|
| `agents/*` | `api/`, `dashboard/`, `reports/` |
| `knowledge/` | `agents/*`, `api/` |
| `nlp/` | `agents/*`, `orchestrator/` |
| `ingestion/` | `agents/*`, `knowledge/` directly (uses event bus) |
| `reports/` | `ingestion/`, `nlp/` |

### 4.3 Data Flow Direction

```
Sources → ingestion/ → nlp/ → knowledge/ → agents/ → orchestrator/ → reports/ → api/ → dashboard/
```

Data flows left-to-right. No module should reach backward for raw data — everything passes through the knowledge layer.

---

## 5. Testing Strategy

### 5.1 Per-Module Testing

| Module | Test Type | Tooling |
|--------|-----------|---------|
| `core/` | Unit tests | pytest |
| `ingestion/` | Unit + integration (mock sources) | pytest, responses, VCR.py |
| `nlp/` | Unit + accuracy benchmarks | pytest, custom evaluation harness |
| `knowledge/` | Unit + integration (test Neo4j) | pytest, testcontainers |
| `agents/` | Unit + scenario-based validation | pytest, custom incident fixtures |
| `orchestrator/` | Unit + workflow integration | pytest, Celery test mode |
| `api/` | Unit + endpoint integration | pytest, httpx, FastAPI TestClient |
| `dashboard/` | Component + E2E | Jest, Playwright |
| `reports/` | Unit + snapshot tests | pytest, visual regression |

### 5.2 Cross-Module Tests

- **Pipeline integration tests:** Feed a known incident through the full pipeline and validate report output against expected baseline.
- **Knowledge graph consistency tests:** Verify that agent writes produce valid, non-contradictory graph structures.
- **Determinism tests:** Same input data should produce identical agent outputs.

---

## 6. Dependency Direction (Safe Flow)

```
1. core/ (schemas, config, events, logging)
2. ingestion/ (source adapters, normalization)
3. nlp/ (entity extraction, relation extraction, sentiment)
4. knowledge/ (graph, vector store, temporal, RAG)
5. agents/ (nine analytical agents)
6. orchestrator/ (workflow coordination)
7. reports/ (intelligence product generation)
8. api/ (REST/GraphQL/WebSocket)
9. dashboard/ (frontend)
```

Each layer may depend on layers above it (lower numbers) but never on layers below it.

---

## 7. Ownership Rules

**Python owns:**
- all agent logic
- data ingestion and NLP
- orchestration and workflow management
- analytics, reporting, and API
- frontend dashboard

**Knowledge Graph (Neo4j) owns:**
- entity and relationship truth
- temporal event history
- provenance chains
- analytical conclusions

**Shared schemas own:**
- data contracts between modules
- event bus message formats
- API request/response models
- report template structures

---

## 8. Module Success Criteria

The module breakdown is working well if:

- new OSINT sources can be added by implementing a single `SourceAdapter`
- new agent types can be added by extending `BaseAgent` without modifying the orchestrator
- the knowledge graph can be queried independently of any agent
- agents can be tested with mock graph data without real OSINT feeds
- report templates can be modified without touching agent logic
- the system can operate with some agents disabled (graceful degradation)
- every analytical conclusion is traceable through the provenance chain to its source data
