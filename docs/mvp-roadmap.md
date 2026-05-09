# GICAP — MVP Roadmap

## 1. Purpose

This document defines a phased roadmap for delivering the MVP of **GICAP** — the Geopolitical Intelligence & Conflict Analysis Platform.

The MVP proves that:

- OSINT data can be ingested and structured at useful speed
- a knowledge graph can represent geopolitical actors and their relationships
- specialized agents can analyze behavior, map impacts, and predict next moves
- human analysts receive actionable, auditable intelligence products
- the system can scale to monitor multiple simultaneous crises

The MVP is **not** the final system. It is the first version that demonstrates the core value proposition to government stakeholders.

---

## 2. MVP Definition

The MVP should be able to:

- ingest data from at least 5 OSINT source types
- extract and resolve entities (countries, leaders, organizations)
- build and query a knowledge graph of geopolitical relationships
- profile decision-maker behavior based on historical data
- assess multi-dimensional impact of a geopolitical incident
- predict probable next actions for each involved party
- generate a structured intelligence report
- present findings through a web-based analyst dashboard

The MVP does **not** need to include:

- classified data handling
- air-gapped deployment
- full satellite imagery analysis
- real-time video/audio processing
- mobile application
- ML model training pipelines (uses pre-trained models)

---

## 3. Delivery Phases

The roadmap is divided into seven phases:

1. **Foundation & Data Contracts**
2. **Data Ingestion Pipeline**
3. **NLP & Knowledge Graph Core**
4. **Core Analytical Agents**
5. **Orchestration & Integration**
6. **Dashboard & Reporting**
7. **Hardening & Government Readiness**

---

## 4. Phase 1: Foundation & Data Contracts

### Goal

Establish project structure, technology stack, shared schemas, and quality gates before any feature work begins.

### Deliverables

- repository skeleton with full module structure
- `pyproject.toml` with dependency management (Poetry/UV)
- `core/` module: configuration, logging, event bus, security utilities
- shared Pydantic schemas for: events, entities, relationships, assessments
- knowledge graph schema design (Neo4j node/edge types and properties)
- CI/CD pipeline skeleton (GitHub Actions / GitLab CI)
- coding standards document
- security policy document
- development environment setup scripts (Docker Compose)

### Technology Decisions to Lock

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Primary Language | Python 3.12+ | AI/ML ecosystem, rapid prototyping, government Python adoption |
| Performance-Critical Components | C++ with pybind11 | Graph algorithms, spatial analysis, high-throughput NLP preprocessing |
| Knowledge Graph | Neo4j 5.x | Mature graph DB, Cypher query language, enterprise support |
| Vector Store | Qdrant / ChromaDB | Semantic search for RAG, document similarity |
| Event Bus | Redis Streams (MVP) → Kafka (production) | Lightweight start, scalable upgrade path |
| API Framework | FastAPI | Async support, auto-docs, type safety |
| Frontend | Next.js 14+ with TypeScript | React ecosystem, SSR, strong typing |
| LLM Integration | LangChain + LangGraph | Agent orchestration, RAG, structured outputs |
| LLM Provider | OpenAI API (MVP) → Local Llama/Mistral (prod) | Fast start, sovereign AI path |
| Task Queue | Celery + Redis | Distributed agent task execution |
| Containerization | Docker + Docker Compose | Reproducible environments |
| Testing | pytest + Jest + Playwright | Full-stack test coverage |

### Exit Criteria

- project builds and runs with `docker compose up`
- all shared schemas are defined and importable
- CI pipeline runs linting (ruff, mypy) and test skeleton
- knowledge graph schema is documented and validated
- development environment works for all team members

---

## 5. Phase 2: Data Ingestion Pipeline

### Goal

Build the data collection layer that feeds all downstream analysis.

### Deliverables

- `ingestion/` module with source adapter framework
- minimum 5 working source adapters:
  1. **GDELT Event Database** — global event monitoring
  2. **ACLED Conflict Data** — armed conflict and political violence
  3. **NewsAPI / GDELT DOC** — global news article ingestion
  4. **UN Digital Library** — resolutions, session records
  5. **SpiderFoot** — OSINT reconnaissance for flagged entities
- event normalization into unified schema
- deduplication engine (content hashing + semantic similarity)
- preliminary severity scoring
- ingestion scheduler (configurable polling intervals)
- source health monitoring and alerting

### Key Technical Components

```python
# Source adapter interface
class SourceAdapter(ABC):
    @abstractmethod
    async def fetch(self, since: datetime) -> list[RawEvent]: ...
    
    @abstractmethod
    def health_check(self) -> SourceHealth: ...

# Normalized event schema
class RawEvent(BaseModel):
    source_id: str
    source_type: SourceType
    timestamp: datetime
    title: str
    content: str
    entities_raw: list[str]
    location: GeoLocation | None
    severity_preliminary: float  # 0.0 - 1.0
    source_url: str
    source_credibility: float
    raw_metadata: dict
```

### Test Focus

- each adapter returns valid data from mock responses
- deduplication correctly merges near-duplicate events
- severity scoring produces consistent results
- scheduler respects rate limits and polling intervals
- error handling degrades gracefully on source failures

### Exit Criteria

- ingestion pipeline processes ≥100 events/hour from combined sources
- event data is normalized, deduplicated, and stored
- source health dashboard shows adapter status
- all adapters have integration tests with recorded fixtures

---

## 6. Phase 3: NLP & Knowledge Graph Core

### Goal

Transform raw text into structured facts and store them in a queryable knowledge graph.

### Deliverables

- `nlp/` module with full processing pipeline:
  - Named Entity Recognition (spaCy + custom models)
  - Relation extraction (transformer-based)
  - Event type classification
  - Sentiment and rhetoric analysis
  - Multi-language translation (at least: English, Arabic, Russian, Chinese, French)
- `knowledge/` module:
  - Neo4j graph client with connection pooling
  - Graph schema implementation (all node types, edge types, temporal properties)
  - Cypher query library for common traversal patterns
  - Vector store integration for semantic search
  - RAG engine for contextual document retrieval
  - Provenance tracking (every fact linked to its source)

### Knowledge Graph Schema Implementation

```
Node Types:
  Person(name, title, nationality, birth_date, political_party, profile_summary)
  Organization(name, type, headquarters, founding_date, description)
  Country(name, iso_code, region, government_type, population, gdp)
  MilitaryUnit(name, branch, country, size, capability_class)
  Event(type, date, location, severity, description, source_count)
  Treaty(name, type, signed_date, status, parties)
  Resource(name, type, location, strategic_value)
  Region(name, type, countries, strategic_significance)

Edge Types:
  LEADS(since, until, role, confidence)
  ALLIED_WITH(type, since, strength, evidence_count)
  HOSTILE_TO(type, since, severity, evidence_count)
  TRADES_WITH(volume_usd, commodities, dependency_score)
  MET_WITH(date, location, agenda, outcome)
  DECIDED(date, type, impact_score)
  CAUSED(confidence, mechanism, time_lag)
  AFFECTED(dimension, severity, timeframe)
  CONTROLS(type, share, since)
  OWNS_STAKE_IN(percentage, since, through)
  SANCTIONED(type, date, severity, source)
  SIMILAR_TO(dimensions, similarity_score)
  EVIDENCED_BY(confidence, extraction_method)
```

### Test Focus

- NER extracts known entities from geopolitical text with ≥85% F1 score
- relation extraction correctly identifies relationships between entities
- knowledge graph stores and retrieves entities with full metadata
- RAG engine returns relevant context for analytical queries
- provenance chain is unbroken from source document to graph node

### Exit Criteria

- NLP pipeline processes ingested events into structured entities and relations
- knowledge graph contains ≥1000 connected entities from initial data load
- graph traversal queries execute in <2 seconds for 3-hop patterns
- RAG engine retrieves relevant context for sample analytical questions
- all data has provenance tracking to original sources

---

## 7. Phase 4: Core Analytical Agents

### Goal

Implement the core analytical agents that transform structured data into intelligence.

### Deliverables

- `agents/base/` — BaseAgent framework with lifecycle management
- Phase 4A agents (data-dependent, build first):
  - **Entity Resolution Agent** — full entity disambiguation and linking
  - **Relationship Mapping Agent** — alliance, trade, corporate, and personal network mapping
  - **Behavioral Analysis Agent** — leader profiling and decision pattern analysis
- Phase 4B agents (analysis-dependent, build second):
  - **Geopolitical Context Agent** — historical precedent retrieval, structural analysis
  - **Impact Assessment Agent** — multi-dimensional impact evaluation
  - **Prediction Agent** — game-theoretic and behavioral next-move forecasting
- Phase 4C agents (synthesis, build last):
  - **Scenario Generation Agent** — what-if trajectory modeling
  - **Synthesis & Reporting Agent** — output consolidation and report drafting

### BaseAgent Contract

```python
class BaseAgent(ABC):
    """All agents implement this contract."""
    
    @abstractmethod
    async def execute(self, context: IncidentContext) -> AgentResult:
        """Run the agent's analysis for a given incident."""
        ...
    
    @abstractmethod
    def validate_output(self, result: AgentResult) -> ValidationReport:
        """Verify output quality and completeness."""
        ...
    
    @property
    @abstractmethod
    def dependencies(self) -> list[type["BaseAgent"]]:
        """Which agents must complete before this one can run."""
        ...
    
    @property
    @abstractmethod
    def timeout_seconds(self) -> int:
        """Maximum execution time before forced termination."""
        ...
```

### Agent Implementation Details

#### Behavioral Analysis Agent — Deep Dive

This is the most complex agent. It evaluates leaders and decision-makers across multiple dimensions:

```
Behavioral Profile Structure:
├── Identity
│   ├── biographical data
│   ├── political affiliation
│   └── ideological markers
├── Decision History
│   ├── major policy decisions (chronological)
│   ├── votes and legislative actions
│   ├── executive orders and directives
│   └── military authorization decisions
├── Relationship Network
│   ├── advisor circle composition
│   ├── meeting frequency matrix
│   ├── diplomatic visit patterns
│   └── corporate/financial ties
├── Communication Analysis
│   ├── public speech rhetoric patterns
│   ├── media interaction style
│   ├── social media behavior
│   └── rhetoric-to-action consistency score
├── Pressure Indicators
│   ├── domestic approval ratings
│   ├── upcoming elections
│   ├── protest movements
│   ├── economic conditions under their watch
│   └── party/coalition stability
└── Predictive Indicators
    ├── historical behavior in similar situations
    ├── red lines (stated and demonstrated)
    ├── risk tolerance profile
    └── escalation/de-escalation tendency
```

#### Prediction Agent — Model Stack

The Prediction Agent uses a layered approach:

1. **Behavioral Pattern Matching** — "What has this leader done in similar past situations?"
2. **Game Theory Models** — Nash equilibrium analysis for multi-actor conflicts
3. **Constraint Analysis** — What can each actor actually do given their military, economic, and political constraints?
4. **LLM Reasoning** — Structured chain-of-thought analysis with explicit assumptions
5. **Ensemble Scoring** — Weighted combination of all model outputs with confidence calibration

### Test Focus

- each agent produces valid output for known historical incidents
- agent dependency ordering is correctly enforced
- agents degrade gracefully on incomplete input data
- behavioral profiles match expert analyst assessments for known leaders
- predictions are evaluated against known historical outcomes (backtesting)

### Exit Criteria

- all 9 agents execute successfully on a test incident
- agent pipeline produces a complete analytical package
- behavioral profiles cover at least 50 current world leaders
- prediction accuracy backtesting shows above-chance performance
- each agent has comprehensive unit and integration tests

---

## 8. Phase 5: Orchestration & Integration

### Goal

Wire all agents into a coordinated pipeline that activates automatically on new incidents.

### Deliverables

- `orchestrator/` module with full workflow engine
- incident lifecycle management (detected → analyzing → assessed → monitoring → archived)
- agent dependency graph resolution and parallel execution
- priority-based scheduling (CRITICAL/HIGH/MEDIUM/LOW)
- failure handling with bounded retries and fallback behavior
- per-incident audit trail
- event bus integration (agent-to-agent notifications)
- task queue for distributed agent execution

### Workflow Definitions

```python
# Full Analysis Pipeline (CRITICAL/HIGH incidents)
FULL_ANALYSIS = Pipeline(
    name="full_analysis",
    stages=[
        Stage("ingest", agents=[IngestionAgent]),
        Stage("identify", agents=[EntityResolutionAgent]),
        Stage("map", agents=[RelationshipMappingAgent]),
        Stage("analyze", agents=[                      # parallel
            BehavioralAnalysisAgent,
            GeopoliticalContextAgent,
        ]),
        Stage("assess", agents=[ImpactAssessmentAgent]),
        Stage("predict", agents=[PredictionAgent]),
        Stage("scenario", agents=[ScenarioGenerationAgent]),
        Stage("synthesize", agents=[SynthesisAgent]),
    ]
)

# Update Pipeline (escalation of existing incident)
UPDATE_ANALYSIS = Pipeline(
    name="update_analysis",
    stages=[
        Stage("refresh", agents=[EntityResolutionAgent, RelationshipMappingAgent]),
        Stage("reassess", agents=[ImpactAssessmentAgent, PredictionAgent]),
        Stage("resynthesize", agents=[SynthesisAgent]),
    ]
)
```

### Test Focus

- full pipeline executes end-to-end for a mock incident
- agent ordering respects dependency graph
- parallel agents execute concurrently
- pipeline handles agent failures without crashing
- audit trail records every agent invocation and output

### Exit Criteria

- end-to-end pipeline processes a new incident from detection to report
- pipeline respects priority levels and SLAs
- failure handling is tested for every agent
- audit trail is complete and queryable

---

## 9. Phase 6: Dashboard & Reporting

### Goal

Deliver the analyst-facing interfaces for consuming intelligence products.

### Deliverables

- `api/` module — REST and GraphQL endpoints with authentication
- `dashboard/` — React/Next.js analyst workstation:
  - **Global Situation Map** — Mapbox/Leaflet with event markers, heat maps, and movement arrows
  - **Knowledge Graph Explorer** — Interactive force-directed graph (D3.js / Cytoscape.js) with entity filtering, relationship type toggling, and temporal playback
  - **Actor Profile View** — Decision timeline, behavioral radar chart, relationship network
  - **Incident Analysis View** — Timeline, impact matrix, prediction cards, scenario trees
  - **Alert Feed** — Real-time event stream with severity filtering
  - **Report Library** — Browse, search, and download generated reports
- `reports/` module — Formatted intelligence products:
  - Situation Report (SITREP)
  - Actor Profile Brief
  - Impact Assessment
  - Prediction & Scenario Brief
  - Full Intelligence Estimate

### Dashboard Design Requirements

| View | Key Feature | Priority |
|------|------------|----------|
| Situation Map | Interactive globe with live events | P0 |
| Knowledge Graph | Entity relationship explorer with filters | P0 |
| Incident Timeline | Chronological event + prediction view | P0 |
| Actor Profiles | Behavioral analysis summary cards | P1 |
| Scenario Trees | Interactive branching outcome explorer | P1 |
| Alert Feed | Real-time filtered notification stream | P1 |
| Report Viewer | PDF/HTML report preview and download | P2 |

### Test Focus

- API endpoints return correct data with proper authentication
- dashboard renders correctly with production-scale data
- knowledge graph visualization handles ≥500 nodes without performance degradation
- report generation produces valid PDF/HTML output
- WebSocket alerts are delivered within 5 seconds of detection

### Exit Criteria

- analysts can log in, view active incidents, explore the knowledge graph, and download reports
- dashboard loads within 3 seconds for typical views
- at least one complete demo scenario works end-to-end from ingestion to report download
- all API endpoints have authentication and authorization
- frontend passes accessibility checks (WCAG 2.1 AA)

---

## 10. Phase 7: Hardening & Government Readiness

### Goal

Transform the MVP into a system that meets government deployment standards.

### Deliverables

- **Security hardening:**
  - full RBAC implementation with clearance levels
  - API rate limiting and abuse detection
  - encrypted data at rest (AES-256) and in transit (TLS 1.3)
  - audit log immutability (append-only, cryptographically chained)
  - vulnerability scanning and penetration testing
  - STIG/STR compliance checklist (for government IT standards)

- **Reliability hardening:**
  - agent timeout and circuit breaker patterns
  - knowledge graph backup and recovery procedures
  - graceful degradation under partial system failure
  - chaos testing for agent failure scenarios

- **Performance hardening:**
  - C++ acceleration for hot-path graph algorithms
  - knowledge graph query optimization and indexing
  - NLP pipeline batching and GPU acceleration
  - load testing for concurrent analyst sessions

- **Operational readiness:**
  - deployment documentation (on-premise and cloud)
  - operator runbooks for common failure scenarios
  - monitoring dashboards (Grafana + Prometheus)
  - alerting rules for system health
  - user training materials for analysts
  - data retention and archival policies

- **Compliance:**
  - data provenance audit capability
  - GDPR/privacy compliance for personal data handling
  - export control compliance documentation
  - government security clearance compatibility assessment

### Exit Criteria

- system passes security audit with no critical findings
- 99.9% uptime during 30-day burn-in test
- full incident analysis completes within SLA targets under load
- all operational documentation is complete
- system is deployable to a government-approved environment

---

## 11. Required Technology Stack — Complete Reference

### Core Languages

| Language | Usage | Rationale |
|----------|-------|-----------|
| **Python 3.12+** | Primary language for all agents, orchestration, API, NLP | AI/ML ecosystem maturity, government adoption |
| **C++20** | Performance-critical graph algorithms, spatial analysis, high-throughput NLP preprocessing | 10-100x speedup for compute-intensive operations |
| **TypeScript** | Frontend dashboard (Next.js/React) | Type safety, React ecosystem |
| **Cypher** | Knowledge graph queries (Neo4j) | Native graph query language |

### AI & Machine Learning

| Library/Tool | Purpose |
|-------------|---------|
| **LangChain** | LLM application framework, prompt management, chains |
| **LangGraph** | Multi-agent orchestration, stateful workflows |
| **OpenAI API** | LLM inference (GPT-4o for MVP) |
| **Ollama / vLLM** | Local LLM inference for production (Llama 3, Mistral) |
| **spaCy** | NLP: tokenization, NER, dependency parsing |
| **Hugging Face Transformers** | Fine-tuned models for relation extraction, sentiment, classification |
| **sentence-transformers** | Document and entity embeddings |
| **scikit-learn** | Classical ML: clustering, classification, evaluation |
| **NetworkX** | Graph analysis algorithms (Python-side) |
| **PyTorch** | Custom model training and inference |

### Knowledge & Data Storage

| Technology | Purpose |
|-----------|---------|
| **Neo4j 5.x** | Primary knowledge graph database |
| **Qdrant** | Vector store for semantic search and RAG |
| **PostgreSQL** | Relational data: users, audit logs, configs |
| **TimescaleDB** | Time-series event data and trend analysis |
| **Redis** | Caching, event bus (Streams), session store |
| **MinIO / S3** | Document and report artifact storage |

### OSINT & Data Collection

| Tool | Purpose |
|------|---------|
| **SpiderFoot** | Automated OSINT reconnaissance |
| **GDELT API** | Global event monitoring database |
| **ACLED API** | Armed conflict and political violence data |
| **NewsAPI / MediaStack** | Global news aggregation |
| **Trafilatura** | Web content extraction and cleaning |
| **Scrapy** | Structured web scraping for government records |
| **Tweepy / snscrape** | Social media data collection |
| **pycountry** | Country code and metadata resolution |
| **geopy** | Geocoding and location resolution |

### API & Backend

| Technology | Purpose |
|-----------|---------|
| **FastAPI** | Async REST API framework |
| **Strawberry GraphQL** | GraphQL endpoint for graph queries |
| **Celery** | Distributed task queue for agent execution |
| **Pydantic v2** | Data validation and serialization |
| **SQLAlchemy** | ORM for PostgreSQL |
| **Alembic** | Database migration management |
| **python-jose** | JWT authentication |
| **passlib** | Password hashing |

### Frontend & Visualization

| Technology | Purpose |
|-----------|---------|
| **Next.js 14+** | React framework with SSR |
| **TypeScript** | Type-safe frontend development |
| **D3.js** | Custom data visualizations |
| **Cytoscape.js** | Interactive knowledge graph visualization |
| **Mapbox GL JS / Leaflet** | Geospatial event mapping |
| **Recharts** | Dashboard charts and metrics |
| **Zustand** | Lightweight state management |
| **TanStack Query** | Server state management |
| **Shadcn/ui** | Component library |

### C++ Performance Layer

| Library | Purpose |
|---------|---------|
| **pybind11** | Python-C++ binding for hot-path acceleration |
| **Boost.Graph** | High-performance graph algorithms |
| **CGAL** | Computational geometry for spatial analysis |
| **spdlog** | High-performance structured logging |
| **nlohmann/json** | JSON parsing in C++ |
| **CMake** | C++ build system |
| **GoogleTest** | C++ unit testing |
| **clang-tidy** | C++ static analysis |

### Infrastructure & DevOps

| Technology | Purpose |
|-----------|---------|
| **Docker** | Containerization |
| **Docker Compose** | Local multi-service orchestration |
| **Kubernetes** | Production container orchestration |
| **Terraform** | Infrastructure as Code |
| **GitHub Actions / GitLab CI** | CI/CD pipelines |
| **Grafana** | Monitoring dashboards |
| **Prometheus** | Metrics collection |
| **Loki** | Log aggregation |
| **HashiCorp Vault** | Secrets management |

### Quality & Testing

| Tool | Purpose |
|------|---------|
| **pytest** | Python testing framework |
| **pytest-asyncio** | Async test support |
| **testcontainers** | Dockerized test dependencies (Neo4j, Redis) |
| **responses / VCR.py** | HTTP mock fixtures |
| **ruff** | Python linter (fast, Rust-based) |
| **mypy** | Python type checking |
| **black** | Python code formatting |
| **Jest** | JavaScript/TypeScript testing |
| **Playwright** | E2E browser testing |
| **Bandit** | Python security linting |

---

## 12. Milestone Summary

| Milestone | Target | Key Outcome |
|-----------|--------|-------------|
| **A** | Foundation | Project skeleton, schemas, CI pipeline, dev environment |
| **B** | Ingestion | 5+ OSINT sources feeding normalized events |
| **C** | Knowledge Core | NLP pipeline + Neo4j graph with 1000+ entities |
| **D** | Agents MVP | All 9 agents producing analytical outputs |
| **E** | Full Pipeline | End-to-end incident → report workflow |
| **F** | Dashboard | Analyst-facing web interface with graph explorer |
| **G** | Gov-Ready | Security hardened, documented, deployable |

---

## 13. MVP Anti-Patterns to Avoid

- building a dashboard before the knowledge graph works
- using LLMs for everything instead of structured algorithms where appropriate
- ingesting classified data before OSINT pipeline is proven
- building distributed infrastructure before single-machine pipeline works
- skipping provenance tracking — every conclusion must be traceable
- allowing agents to write contradictory data without reconciliation
- hardcoding country or leader data instead of making it data-driven
- building real-time streaming before batch analysis works correctly
- treating LLM outputs as facts without validation
- ignoring multi-language support until it becomes critical

---

## 14. MVP Success Definition

The MVP is successful if it can:

- detect a real geopolitical incident from OSINT feeds within 30 minutes
- correctly identify all major involved parties and their relationships
- produce behavioral profiles that align with expert analyst assessments
- generate impact assessments covering military, economic, and political dimensions
- predict next moves with explicit reasoning chains and confidence scores
- deliver a structured intelligence report that a human analyst finds useful
- trace every conclusion back to its source evidence
- scale to monitor at least 3 simultaneous global crises

---

## 15. Immediate Next Build Steps

1. **Create the repository skeleton** with full module structure
2. **Define shared Pydantic schemas** for events, entities, relationships
3. **Implement Neo4j knowledge graph schema** with seed data for 10 countries and 20 leaders
4. **Build the GDELT ingestion adapter** as the first data source
5. **Implement the NER pipeline** using spaCy for entity extraction from news
6. **Build the Entity Resolution Agent** as the first working agent
7. **Wire ingestion → NLP → graph → agent** into a minimal end-to-end pipeline

That sequence delivers the fastest path to a credible and demonstrable first version.
