# SPMO Prototype System Design

## 1. System Overview

A full-stack prototype implementing the Strategic Project Management Ontology (SPMO) theory from the monograph "面向组织战略的项目管理本体论". The system includes:

- **Neo4j knowledge graph** as the SSIL (Strategic Semantic Intermediate Layer) data layer
- **Flask + D3.js/Cytoscape.js** for backend API and interactive visualization
- **Management Simulation Engine** for SOIM dynamics and strategic scenario simulation
- **AI Enhancement Layer** (L1-L4) for NLP query, semantic annotation, anomaly detection

## 2. Architecture (Five-Layer Stack from Ch10)

```
┌─────────────────────────────────────────────────┐
│  L5: AI Enhancement Layer (L1-L4 from Ch11/12)  │
│  L1 Natural Language Query → Cypher             │
│  L2 Semantic Annotation (text→SSIL mapping)     │
│  L3 Anomaly Detection & Pattern Recognition     │
│  L4 Decision Recommendation (mock)              │
├─────────────────────────────────────────────────┤
│  L4: Visualization & Interaction Layer           │
│  Cytoscape.js SSIL Graph + D3.js Dashboards     │
│  Role-based views (Executive/PM/Analyst)        │
├─────────────────────────────────────────────────┤
│  L3: Integration Layer (Simulation Engine)       │
│  SOIM Dynamics Simulator                        │
│  Scenario Sandbox (PortfolioValueSimulation)    │
│  Decision Lineage Tracker                       │
├─────────────────────────────────────────────────┤
│  L2: Computation/Function Layer                  │
│  StrategicAlignmentScore                        │
│  CapabilityGapAnalysis                          │
│  PortfolioValueSimulation                       │
│  ValueRealizationTracker                        │
├─────────────────────────────────────────────────┤
│  L1: Knowledge Graph Layer (Neo4j)               │
│  9 Object Types → Node Labels                   │
│  9 Link Types → Relationship Types              │
│  5 Action Types → Transactional Operations      │
│  DecisionEvent + Realizes-Via → Decision Lineage│
└─────────────────────────────────────────────────┘
```

## 3. Ontology Schema (Ch6/Ch7)

### 3.1 Nine Object Types (Node Labels)

| # | Object | Label | Key Properties |
|---|--------|-------|----------------|
| 1 | StrategicObjective | `StrategicObjective` | name, description, priority, timeHorizon, current_achievement, target_metric |
| 2 | OrganizationalCapability | `OrganizationalCapability` | name, description, current_level, target_level, delta_gap |
| 3 | Project | `Project` | name, ntcp_score{N,T,C,P}, status, start_date, end_date, budget, spent |
| 4 | Deliverable | `Deliverable` | name, description, completion_pct, quality_score |
| 5 | Stakeholder | `Stakeholder` | name, role, influence_level, interest_level, position |
| 6 | Resource | `Resource` | name, type{human/financial/technical}, quantity, availability |
| 7 | ValueOutcome | `ValueOutcome` | name, metric_type, expected_value, actual_value, realization_pct |
| 8 | StrategicRisk | `StrategicRisk` | name, probability, impact, severity, mitigation_status |
| 9 | DecisionEvent | `DecisionEvent` | action_type, rationale, expected_impact, actual_impact, timestamp, actor |

### 3.2 Nine Link Types (Relationship Types)

| # | Link | Type | Source→Target | Properties |
|---|------|------|---------------|------------|
| 1 | Contributes-To | `CONTRIBUTES_TO` | Project→StrategicObjective | weight(0-1), confidence(0-1) |
| 2 | Enables | `ENABLES` | OrganizationalCapability→Project | strength, criticality |
| 3 | Requires | `REQUIRES` | Project→Resource | quantity, criticality |
| 4 | Generates | `GENERATES` | Deliverable→ValueOutcome | contribution_weight |
| 5 | Conflicts-With | `CONFLICTS_WITH` | Project→Project | conflict_type, severity |
| 6 | Sequences-With | `SEQUENCES_WITH` | Project→Project | dependency_type, lag_time |
| 7 | Affects | `AFFECTS` | StrategicRisk→StrategicObjective | impact_magnitude |
| 8 | Mitigates | `MITIGATES` | Project→StrategicRisk | mitigation_effectiveness |
| 9 | Realizes-Via | `REALIZES_VIA` | DecisionEvent→StrategicObjective | context_snapshot |

### 3.3 Five Action Types

| # | Action | Description | Pre-conditions |
|---|--------|-------------|----------------|
| 1 | StrategicApprove | Approve new strategic project | Project has CONTRIBUTES_TO links |
| 2 | Reprioritize | Change project priority/weight | Project is active |
| 3 | StrategicTerminate | Terminate strategic project | DecisionEvent recorded |
| 4 | Redirect | Redirect project to new objective | New CONTRIBUTES_TO link defined |
| 5 | CapabilityInvest | Invest in capability building | Target capability defined |

### 3.4 Four Strategic Value Functions

1. **StrategicAlignmentScore**: For each StrategicObjective, compute weighted sum of contributing projects' alignment scores. Global score = average across all objectives.
2. **CapabilityGapAnalysis**: For each OrganizationalCapability, compute delta = target_level - current_level. Aggregate gap across capabilities.
3. **PortfolioValueSimulation**: Monte Carlo simulation of portfolio value under different scenarios (reprioritize, terminate, redirect).
4. **ValueRealizationTracker**: Track expected vs actual value outcomes over time. Compute realization_pct and prediction error.

## 4. Simulation Engine

### 4.1 SOIM Dynamics Simulator

Simulates the three SOIM dimensions over time:
- **Semantic Attenuation (语义衰减)**: Link confidence decays over time without maintenance
- **Dynamic Drift (动态漂移)**: Strategic priorities shift, causing misalignment
- **Decision Fault (决策断层)**: Time lag between strategic change and project response

Parameters:
- `tau_decay`: confidence decay rate (default 0.05/quarter)
- `tau_drift`: strategy drift frequency (default 0.2/year)
- `tau_fault`: decision response delay (default 2 quarters)

### 4.2 Organization Scenario Simulator

Pre-built scenarios:
- **Enterprise (Tech Company)**: High competition, fast drift, short cycles
- **Government Agency**: Multi-stakeholder, compliance-heavy, slow cycles
- **Non-profit**: Value-driven, resource-constrained, long cycles

Each scenario includes:
- Pre-populated SSIL graph with realistic objects and links
- Event timeline generator (strategy shifts, market changes, resource changes)
- KPI tracker (alignment score, capability gaps, value realization)

### 4.3 AI Enhancement Comparison

Compare decision quality under 3 conditions:
1. **No SPMO** (baseline): Intuition-based decisions
2. **SPMO only**: Structured ontology, manual analysis
3. **SPMO + AI (L1-L4)**: AI-enhanced perception, annotation, analysis

## 5. Project Structure

```
spmo-prototype/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── app/
│   ├── __init__.py              # Flask app factory
│   ├── config.py                # Configuration
│   ├── models/
│   │   ├── __init__.py
│   │   ├── graph.py             # Neo4j connection & query helpers
│   │   ├── ontology.py          # 9 objects + 9 links schema
│   │   └── actions.py           # 5 action types as transactions
│   ├── services/
│   │   ├── __init__.py
│   │   ├── spmo_service.py      # CRUD operations for SSIL
│   │   ├── value_functions.py   # 4 strategic value functions
│   │   ├── simulation.py        # SOIM dynamics + scenario engine
│   │   └── ai_layer.py          # AI enhancement (L1-L4)
│   ├── api/
│   │   ├── __init__.py
│   │   ├── objects.py           # REST API for 9 object types
│   │   ├── links.py             # REST API for 9 link types
│   │   ├── actions.py           # REST API for 5 action types
│   │   ├── analytics.py         # REST API for value functions
│   │   ├── simulation.py        # REST API for simulation engine
│   │   └── ai.py                # REST API for AI layer
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html           # Dashboard
│   │   ├── graph.html           # SSIL graph visualization
│   │   ├── objects/
│   │   │   ├── list.html
│   │   │   ├── detail.html
│   │   │   └── form.html
│   │   ├── analytics.html       # Value function dashboards
│   │   ├── simulation.html      # Simulation controls
│   │   └── ai.html              # AI layer interface
│   └── static/
│       ├── css/
│       │   └── style.css
│       └── js/
│           ├── graph.js         # Cytoscape.js SSIL visualization
│           ├── dashboard.js     # D3.js dashboard charts
│           ├── simulation.js    # Simulation controls & viz
│           └── ai.js            # AI layer interaction
├── seed/
│   ├── schema.cypher            # Neo4j schema (constraints, indexes)
│   ├── enterprise_seed.cypher   # Enterprise scenario data
│   ├── government_seed.cypher   # Government scenario data
│   └── nonprofit_seed.cypher    # Non-profit scenario data
├── tests/
│   ├── test_ontology.py
│   ├── test_value_functions.py
│   ├── test_simulation.py
│   └── test_api.py
└── docs/
    └── design.md                # This file
```

## 6. API Design

### Objects CRUD
- `GET    /api/objects/<type>`           - List all objects of type
- `GET    /api/objects/<type>/<id>`      - Get object detail
- `POST   /api/objects/<type>`           - Create object
- `PUT    /api/objects/<type>/<id>`      - Update object
- `DELETE /api/objects/<type>/<id>`      - Delete object

### Links CRUD
- `GET    /api/links/<type>`             - List all links of type
- `POST   /api/links/<type>`             - Create link
- `PUT    /api/links/<type>/<id>`        - Update link
- `DELETE /api/links/<type>/<id>`        - Delete link
- `GET    /api/graph`                    - Full SSIL graph (for visualization)

### Actions
- `POST   /api/actions/strategic-approve`    - Approve project
- `POST   /api/actions/reprioritize`         - Reprioritize
- `POST   /api/actions/strategic-terminate`  - Terminate
- `POST   /api/actions/redirect`             - Redirect
- `POST   /api/actions/capability-invest`    - Invest in capability

### Analytics (Value Functions)
- `GET  /api/analytics/alignment-score`          - StrategicAlignmentScore
- `GET  /api/analytics/capability-gap`           - CapabilityGapAnalysis
- `GET  /api/analytics/portfolio-simulation`     - PortfolioValueSimulation
- `GET  /api/analytics/value-realization`        - ValueRealizationTracker
- `GET  /api/analytics/dashboard`                - Aggregated dashboard data

### Simulation
- `POST /api/simulation/init`               - Initialize simulation scenario
- `POST /api/simulation/step`               - Advance one time step
- `POST /api/simulation/soim`               - Run SOIM dynamics
- `GET  /api/simulation/status`             - Current simulation state
- `POST /api/simulation/compare`            - Compare conditions (no-SPMO/SPMO/SPMO+AI)

### AI Layer
- `POST /api/ai/query`                      - L1: Natural language → Cypher
- `POST /api/ai/annotate`                   - L2: Semantic annotation
- `POST /api/ai/detect-anomalies`           - L3: Anomaly detection
- `POST /api/ai/recommend`                  - L4: Decision recommendation

## 7. Tech Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Database | Neo4j Community | 5.x |
| Backend | Flask | 3.x |
| Graph Query | Cypher via neo4j-driver | 5.x |
| Frontend | Jinja2 + Cytoscape.js + D3.js | - |
| CSS | Bootstrap 5 | 5.3 |
| Charts | D3.js + Chart.js | 7.x / 4.x |
| Graph Viz | Cytoscape.js | 3.x |
| Container | Docker + Docker Compose | - |
| Python | 3.11+ | - |
| AI (optional) | OpenAI API or local LLM | - |

## 8. Implementation Phases

### Phase 1: Foundation (Core)
- Docker Compose setup (Neo4j + Flask)
- Neo4j schema creation (constraints, indexes)
- 9 object types CRUD API
- 9 link types CRUD API
- Basic SSIL graph visualization (Cytoscape.js)
- Seed data (enterprise scenario)

### Phase 2: Intelligence (Value Functions + Actions)
- 5 action types (transactional operations with DecisionEvent creation)
- 4 strategic value functions
- Analytics dashboard (D3.js)
- Decision lineage visualization

### Phase 3: Simulation (SOIM + Scenarios)
- SOIM dynamics engine
- Three scenario presets (enterprise/government/nonprofit)
- Time-step simulation with visualization
- Comparison dashboard (3 conditions)

### Phase 4: AI Enhancement (L1-L4)
- L1: NL query interface (rule-based Cypher generation)
- L2: Text annotation to SSIL mapping
- L3: Anomaly detection with explanation
- L4: Decision recommendation (mock)
- AI comparison mode in simulation
