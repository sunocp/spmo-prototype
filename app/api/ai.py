import re
import json
from flask import Blueprint, request, jsonify
from ..models.graph import run_query
from ..models.ontology import OBJECT_TYPES, LINK_TYPES
from ..models.repository import get_full_graph

ai_bp = Blueprint("ai", __name__)


# ─── L1: Natural Language → Cypher Query ────────────────────────────

NL_PATTERNS = [
    {
        "pattern": r"(?:which|what)\s+projects?\s+(?:contribute|contributing)\s+(?:to\s+)?(.+)",
        "template": (
            "MATCH (p:Project)-[r:CONTRIBUTES_TO]->(so:StrategicObjective) "
            "WHERE toLower(so.name) CONTAINS toLower($keyword) "
            "RETURN p.name AS project_name, p.status AS status, "
            "r.weight AS contribution_weight, so.name AS objective_name"
        ),
        "param_key": "keyword",
    },
    {
        "pattern": r"(?:show|display|list|get)\s+(?:all\s+)?(\w+)\s+(?:in\s+)?(?:the\s+)?(?:system|ssil|graph)?",
        "template": (
            "MATCH (n:{label}) RETURN n.name AS name, n.status AS status LIMIT 50"
        ),
        "param_key": "label",
    },
    {
        "pattern": r"(?:how\s+many|count)\s+(\w+)",
        "template": "MATCH (n:{label}) RETURN count(n) AS count",
        "param_key": "label",
    },
    {
        "pattern": r"(?:find|show|list)\s+(?:all\s+)?(?:risks?|strategic\s+risks?)",
        "template": (
            "MATCH (r:StrategicRisk) "
            "RETURN r.name AS name, r.probability AS probability, "
            "r.impact AS impact, r.severity AS severity, "
            "r.mitigation_status AS mitigation_status"
        ),
        "param_key": None,
    },
    {
        "pattern": r"(?:what|which)\s+(?:are\s+)?(?:the\s+)?(?:capabilities?|gaps?)",
        "template": (
            "MATCH (c:OrganizationalCapability) "
            "RETURN c.name AS name, c.current_level AS current, "
            "c.target_level AS target, c.delta_gap AS gap "
            "ORDER BY c.delta_gap DESC"
        ),
        "param_key": None,
    },
    {
        "pattern": r"(?:alignment|score|how\s+aligned)",
        "template": (
            "MATCH (so:StrategicObjective)<-[r:CONTRIBUTES_TO]-(p:Project) "
            "WHERE p.status = 'active' OR p.status = 'approved' "
            "RETURN so.name AS objective, "
            "sum(r.weight * r.confidence) AS raw_score, "
            "count(p) AS project_count "
            "ORDER BY raw_score DESC"
        ),
        "param_key": None,
    },
]


def _resolve_label(word):
    mapping = {
        "projects": "Project", "project": "Project",
        "objectives": "StrategicObjective", "objective": "StrategicObjective",
        "capabilities": "OrganizationalCapability", "capability": "OrganizationalCapability",
        "deliverables": "Deliverable", "deliverable": "Deliverable",
        "stakeholders": "Stakeholder", "stakeholder": "Stakeholder",
        "resources": "Resource", "resource": "Resource",
        "risks": "StrategicRisk", "risk": "StrategicRisk",
        "decisions": "DecisionEvent", "decision": "DecisionEvent",
        "outcomes": "ValueOutcome", "outcome": "ValueOutcome",
    }
    return mapping.get(word.lower())


@ai_bp.route("/query", methods=["POST"])
def nl_query():
    data = request.get_json() or {}
    query_text = data.get("query", "").strip()
    if not query_text:
        return jsonify({"error": "query required"}), 400

    matched = None
    for pat in NL_PATTERNS:
        m = re.search(pat["pattern"], query_text, re.IGNORECASE)
        if m:
            cypher = pat["template"]
            params = {}
            if pat["param_key"] == "keyword":
                params["keyword"] = m.group(1).strip()
            elif pat["param_key"] == "label":
                label = _resolve_label(m.group(1))
                if not label:
                    continue
                cypher = cypher.replace("{label}", label)
            matched = {"cypher": cypher, "params": params}
            break

    if not matched:
        fallback = (
            "MATCH (n) WHERE n.name IS NOT NULL "
            "RETURN labels(n)[0] AS type, n.name AS name LIMIT 20"
        )
        matched = {"cypher": fallback, "params": {}}

    try:
        results = run_query(matched["cypher"], matched["params"])
        return jsonify({
            "query": query_text,
            "generated_cypher": matched["cypher"],
            "params": matched["params"],
            "results": results,
            "count": len(results),
        })
    except Exception as e:
        return jsonify({"query": query_text, "error": str(e)}), 500


# ─── L2: Semantic Annotation ──────────────────────────────────────

KEYWORD_OBJECT_MAP = {
    "StrategicObjective": ["goal", "objective", "target", "aim", "mission", "vision",
                           "strategic", "goal", "objective", "target"],
    "Project": ["project", "initiative", "program", "effort", "investment"],
    "OrganizationalCapability": ["capability", "capacity", "competence", "ability", "skill"],
    "Stakeholder": ["stakeholder", "sponsor", "owner", "manager", "executive", "leader"],
    "Resource": ["resource", "budget", "fund", "staff", "team", "equipment"],
    "StrategicRisk": ["risk", "threat", "uncertainty", "vulnerability", "exposure"],
    "ValueOutcome": ["outcome", "result", "benefit", "value", "impact", "return"],
    "Deliverable": ["deliverable", "output", "product", "milestone", "artifact"],
}

LINK_KEYWORDS = {
    "CONTRIBUTES_TO": ["contribute", "support", "align", "advance"],
    "ENABLES": ["enable", "allow", "facilitate", "empower"],
    "REQUIRES": ["require", "need", "depend", "consume"],
    "CONFLICTS_WITH": ["conflict", "compete", "interfere", "clash"],
}


@ai_bp.route("/annotate", methods=["POST"])
def annotate():
    data = request.get_json() or {}
    text = data.get("text", "").strip()
    if not text:
        return jsonify({"error": "text required"}), 400

    detected_objects = []
    text_lower = text.lower()
    for obj_type, keywords in KEYWORD_OBJECT_MAP.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                detected_objects.append({
                    "type": obj_type,
                    "keyword": kw,
                    "confidence": 0.7,
                })
                break

    detected_links = []
    for link_type, keywords in LINK_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                detected_links.append({
                    "type": link_type,
                    "keyword": kw,
                    "confidence": 0.6,
                })
                break

    existing = run_query(
        "MATCH (n) WHERE n.name IS NOT NULL "
        "RETURN labels(n)[0] AS type, n.id AS id, n.name AS name LIMIT 100"
    )
    name_matches = []
    for node in existing:
        if node["name"].lower() in text_lower:
            name_matches.append(node)

    return jsonify({
        "text": text,
        "detected_objects": detected_objects,
        "detected_links": detected_links,
        "existing_node_matches": name_matches,
        "annotation_count": len(detected_objects) + len(detected_links) + len(name_matches),
    })


# ─── L3: Anomaly Detection ────────────────────────────────────────

@ai_bp.route("/detect-anomalies", methods=["POST"])
def detect_anomalies():
    anomalies = []

    low_conf = run_query(
        "MATCH (p:Project)-[r:CONTRIBUTES_TO]->(so:StrategicObjective) "
        "WHERE r.confidence < 0.5 "
        "RETURN p.name AS project, so.name AS objective, "
        "r.confidence AS confidence, r.weight AS weight"
    )
    for r in low_conf:
        anomalies.append({
            "type": "LOW_CONFIDENCE_LINK",
            "severity": "high",
            "description": f"Link from '{r['project']}' to '{r['objective']}' has low confidence ({r['confidence']:.2f})",
            "project": r["project"],
            "objective": r["objective"],
        })

    orphan_projects = run_query(
        "MATCH (p:Project) WHERE p.status = 'active' "
        "AND NOT (p)-[:CONTRIBUTES_TO]->(:StrategicObjective) "
        "RETURN p.name AS name, p.id AS id"
    )
    for r in orphan_projects:
        anomalies.append({
            "type": "ORPHAN_PROJECT",
            "severity": "critical",
            "description": f"Active project '{r['name']}' has no CONTRIBUTES_TO links",
            "project_id": r["id"],
        })

    orphan_objectives = run_query(
        "MATCH (so:StrategicObjective) WHERE so.status = 'active' "
        "AND NOT (:Project)-[:CONTRIBUTES_TO]->(so) "
        "RETURN so.name AS name, so.id AS id"
    )
    for r in orphan_objectives:
        anomalies.append({
            "type": "ORPHAN_OBJECTIVE",
            "severity": "high",
            "description": f"Active objective '{r['name']}' has no contributing projects",
            "objective_id": r["id"],
        })

    over_budget = run_query(
        "MATCH (p:Project) WHERE p.spent > p.budget * 0.9 AND p.status = 'active' "
        "RETURN p.name AS name, p.budget AS budget, p.spent AS spent, p.id AS id"
    )
    for r in over_budget:
        anomalies.append({
            "type": "BUDGET_OVERRUN_RISK",
            "severity": "medium",
            "description": f"Project '{r['name']}' has spent {r['spent']:.0f}/{r['budget']:.0f} (>90%)",
            "project_id": r["id"],
        })

    large_gaps = run_query(
        "MATCH (c:OrganizationalCapability) WHERE c.delta_gap > 0.6 "
        "RETURN c.name AS name, c.current_level AS current, "
        "c.target_level AS target, c.delta_gap AS gap"
    )
    for r in large_gaps:
        anomalies.append({
            "type": "LARGE_CAPABILITY_GAP",
            "severity": "medium",
            "description": f"Capability '{r['name']}' has gap of {r['gap']:.2f} (current: {r['current']:.2f}, target: {r['target']:.2f})",
        })

    return jsonify({
        "anomaly_count": len(anomalies),
        "by_severity": {
            "critical": len([a for a in anomalies if a["severity"] == "critical"]),
            "high": len([a for a in anomalies if a["severity"] == "high"]),
            "medium": len([a for a in anomalies if a["severity"] == "medium"]),
        },
        "anomalies": anomalies,
    })


# ─── L4: Decision Recommendation ───────────────────────────────────

@ai_bp.route("/recommend", methods=["POST"])
def recommend():
    data = request.get_json() or {}
    context = data.get("context", "portfolio_optimization")

    recommendations = []

    underperforming = run_query(
        "MATCH (so:StrategicObjective)<-[r:CONTRIBUTES_TO]-(p:Project) "
        "WHERE (p.status = 'active' OR p.status = 'approved') "
        "AND r.weight < 0.3 "
        "RETURN so.name AS objective, p.name AS project, "
        "r.weight AS weight, r.confidence AS confidence "
        "ORDER BY r.weight ASC LIMIT 5"
    )
    for r in underperforming:
        recommendations.append({
            "action": "Reprioritize",
            "target": r["project"],
            "rationale": f"Low contribution ({r['weight']:.2f}) to '{r['objective']}'. Consider redirecting or terminating.",
            "confidence": 0.6,
            "layer": "L4",
        })

    gaps = run_query(
        "MATCH (c:OrganizationalCapability) "
        "WHERE c.delta_gap > 0.5 "
        "OPTIONAL MATCH (c)-[:ENABLES]->(p:Project) "
        "RETURN c.name AS capability, c.delta_gap AS gap, count(p) AS enabled_projects "
        "ORDER BY c.delta_gap DESC LIMIT 3"
    )
    for r in gaps:
        recommendations.append({
            "action": "CapabilityInvest",
            "target": r["capability"],
            "rationale": f"Gap of {r['gap']:.2f} with only {r['enabled_projects']} enabling projects. Investment recommended.",
            "confidence": 0.7,
            "layer": "L4",
        })

    return jsonify({
        "context": context,
        "recommendation_count": len(recommendations),
        "recommendations": recommendations,
        "disclaimer": "L4 recommendations are advisory. Human decision-makers retain final authority.",
    })
