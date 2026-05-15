// SPMO Ontology Schema - Neo4j Constraints & Indexes
// 9 Object Types + 9 Link Types

// ─── Unique ID Constraints (also creates index) ────────────────
CREATE CONSTRAINT IF NOT EXISTS FOR (n:StrategicObjective) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:OrganizationalCapability) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Project) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Deliverable) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Stakeholder) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Resource) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:ValueOutcome) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:StrategicRisk) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:DecisionEvent) REQUIRE n.id IS UNIQUE;

// ─── Name Indexes for Search ───────────────────────────────────
CREATE INDEX IF NOT EXISTS FOR (n:StrategicObjective) ON (n.name);
CREATE INDEX IF NOT EXISTS FOR (n:OrganizationalCapability) ON (n.name);
CREATE INDEX IF NOT EXISTS FOR (n:Project) ON (n.name);
CREATE INDEX IF NOT EXISTS FOR (n:Deliverable) ON (n.name);
CREATE INDEX IF NOT EXISTS FOR (n:Stakeholder) ON (n.name);
CREATE INDEX IF NOT EXISTS FOR (n:Resource) ON (n.name);
CREATE INDEX IF NOT EXISTS FOR (n:ValueOutcome) ON (n.name);
CREATE INDEX IF NOT EXISTS FOR (n:StrategicRisk) ON (n.name);
CREATE INDEX IF NOT EXISTS FOR (n:DecisionEvent) ON (n.name);

// ─── Status Indexes for Filtering ──────────────────────────────
CREATE INDEX IF NOT EXISTS FOR (n:Project) ON (n.status);
CREATE INDEX IF NOT EXISTS FOR (n:StrategicObjective) ON (n.status);
CREATE INDEX IF NOT EXISTS FOR (n:OrganizationalCapability) ON (n.status);

// ─── Relationship Indexes ──────────────────────────────────────
CREATE INDEX IF NOT EXISTS FOR ()-[r:CONTRIBUTES_TO]->() ON (r.weight);
CREATE INDEX IF NOT EXISTS FOR ()-[r:CONTRIBUTES_TO]->() ON (r.confidence);
