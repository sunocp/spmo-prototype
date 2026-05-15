# SPMO Prototype System

A full-stack prototype implementing the **Strategic Project Management Ontology (SPMO)** from the monograph *"面向组织战略的项目管理本体论"*.

## Architecture

Five-layer stack (following Ch10 of the monograph):

```
L5: AI Enhancement Layer (L1-L4)
L4: Visualization & Interaction (Cytoscape.js + D3.js)
L3: Integration Layer (SOIM Simulation Engine)
L2: Computation/Function Layer (Value Functions)
L1: Knowledge Graph Layer (Neo4j)
```

## Key Features

- **Neo4j Knowledge Graph** — 9 object types, 9 link types, 5 action types as SSIL data layer
- **Primitive-level CRUD** — full Create/Read/Update/Delete for all ontology objects and links
- **Strategic Value Functions** — StrategicAlignmentScore, CapabilityGapAnalysis, PortfolioValueSimulation, ValueRealizationTracker
- **SOIM Dynamics Simulator** — 3-dimension (Semantic/Operational/Institutional) simulation with 3 organizational scenarios
- **AI Enhancement Layer** — L1 Natural Language Query, L2 Semantic Annotation, L3 Anomaly Detection, L4 Decision Recommendation
- **Interactive Frontend** — 7 pages including SSIL graph visualization, analytics dashboard, simulation sandbox

## Tech Stack

- **Backend**: Python Flask + Neo4j driver
- **Frontend**: HTML/CSS/JS with Cytoscape.js, D3.js, Bootstrap 5
- **Database**: Neo4j 5.x
- **Deployment**: Docker Compose

## Quick Start

```bash
# Clone the repository
git clone https://github.com/sunocp/spmo-prototype.git
cd spmo-prototype

# Copy environment config
cp .env.example .env

# Start with Docker Compose
docker compose up -d

# Access the application
# http://localhost:5000
```

## Project Structure

```
spmo-prototype/
├── app/
│   ├── api/            # Flask API routes (objects, links, actions, simulation, ai, analytics)
│   ├── models/         # Data models (graph, ontology, repository, actions)
│   ├── services/       # Business logic (value functions)
│   ├── templates/      # HTML templates (7 pages)
│   ├── config.py       # Configuration
│   └── __init__.py     # App factory
├── seed/
│   └── schema.cypher   # Neo4j schema initialization
├── docs/
│   └── design.md       # Detailed design document
├── docker-compose.yml
├── Dockerfile
├── manage.py           # CLI management script
└── requirements.txt
```

## Ontology Schema

### 9 Object Types

| Object | Description |
|--------|-------------|
| StrategicObjective | Strategic goals with priority and metrics |
| OrganizationalCapability | Organizational capabilities with gap analysis |
| Project | Strategic projects with NTCP scores |
| Deliverable | Project outputs with quality metrics |
| Stakeholder | Project stakeholders with influence mapping |
| Resource | Human, financial, and technical resources |
| ValueOutcome | Value metrics with realization tracking |
| StrategicRisk | Risks with probability/impact assessment |
| DecisionEvent | Decision records with lineage tracking |

### 9 Link Types

Contributes-To, Enables, Requires, Generates, Conflicts-With, Sequences-With, Affects, Mitigates, Realizes-Via

### 5 Action Types

StrategicApprove, ResourceReallocate, PriorityAdjust, RiskEscalate, ValueReassess

## License

This project accompanies the academic monograph *"面向组织战略的项目管理本体论"* by Sun Yang.
