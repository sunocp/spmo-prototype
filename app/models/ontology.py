from .graph import run_query, run_write


OBJECT_TYPES = {
    "StrategicObjective": {
        "label": "StrategicObjective",
        "properties": [
            "name", "description", "priority", "time_horizon",
            "current_achievement", "target_metric", "status",
            "created_at", "updated_at",
        ],
        "required": ["name"],
        "defaults": {
            "priority": 0.5,
            "current_achievement": 0.0,
            "status": "active",
        },
    },
    "OrganizationalCapability": {
        "label": "OrganizationalCapability",
        "properties": [
            "name", "description", "current_level", "target_level",
            "delta_gap", "category", "status",
            "created_at", "updated_at",
        ],
        "required": ["name"],
        "defaults": {
            "current_level": 0.0,
            "target_level": 1.0,
            "delta_gap": 1.0,
            "status": "active",
        },
    },
    "Project": {
        "label": "Project",
        "properties": [
            "name", "description", "ntcp_novelty", "ntcp_technology",
            "ntcp_complexity", "ntcp_pace", "status",
            "start_date", "end_date", "budget", "spent",
            "priority_rank", "created_at", "updated_at",
        ],
        "required": ["name"],
        "defaults": {
            "ntcp_novelty": "platform",
            "ntcp_technology": "medium-tech",
            "ntcp_complexity": "array",
            "ntcp_pace": "regular",
            "status": "active",
            "budget": 0.0,
            "spent": 0.0,
        },
    },
    "Deliverable": {
        "label": "Deliverable",
        "properties": [
            "name", "description", "completion_pct", "quality_score",
            "due_date", "status", "created_at", "updated_at",
        ],
        "required": ["name"],
        "defaults": {
            "completion_pct": 0.0,
            "quality_score": 0.0,
            "status": "in_progress",
        },
    },
    "Stakeholder": {
        "label": "Stakeholder",
        "properties": [
            "name", "role", "influence_level", "interest_level",
            "position", "department", "created_at", "updated_at",
        ],
        "required": ["name"],
        "defaults": {
            "influence_level": 0.5,
            "interest_level": 0.5,
            "position": "neutral",
        },
    },
    "Resource": {
        "label": "Resource",
        "properties": [
            "name", "type", "quantity", "availability",
            "unit_cost", "status", "created_at", "updated_at",
        ],
        "required": ["name"],
        "defaults": {
            "type": "human",
            "quantity": 1.0,
            "availability": 1.0,
            "status": "available",
        },
    },
    "ValueOutcome": {
        "label": "ValueOutcome",
        "properties": [
            "name", "metric_type", "expected_value", "actual_value",
            "realization_pct", "measurement_date", "status",
            "created_at", "updated_at",
        ],
        "required": ["name"],
        "defaults": {
            "expected_value": 0.0,
            "actual_value": 0.0,
            "realization_pct": 0.0,
            "status": "expected",
        },
    },
    "StrategicRisk": {
        "label": "StrategicRisk",
        "properties": [
            "name", "description", "probability", "impact",
            "severity", "mitigation_status", "category",
            "created_at", "updated_at",
        ],
        "required": ["name"],
        "defaults": {
            "probability": 0.5,
            "impact": 0.5,
            "severity": 0.5,
            "mitigation_status": "none",
        },
    },
    "DecisionEvent": {
        "label": "DecisionEvent",
        "properties": [
            "action_type", "rationale", "expected_impact",
            "actual_impact", "actor", "timestamp",
            "context_snapshot", "status", "created_at", "updated_at",
        ],
        "required": ["action_type"],
        "defaults": {
            "status": "executed",
        },
    },
}


LINK_TYPES = {
    "CONTRIBUTES_TO": {
        "type": "CONTRIBUTES_TO",
        "source_types": ["Project", "Deliverable"],
        "target_types": ["StrategicObjective"],
        "properties": ["weight", "confidence", "valid_from", "valid_to"],
        "defaults": {"weight": 0.5, "confidence": 0.8},
    },
    "ENABLES": {
        "type": "ENABLES",
        "source_types": ["OrganizationalCapability"],
        "target_types": ["Project", "Deliverable"],
        "properties": ["strength", "criticality"],
        "defaults": {"strength": 0.5, "criticality": "medium"},
    },
    "REQUIRES": {
        "type": "REQUIRES",
        "source_types": ["Project"],
        "target_types": ["Resource"],
        "properties": ["quantity", "criticality"],
        "defaults": {"quantity": 1.0, "criticality": "medium"},
    },
    "GENERATES": {
        "type": "GENERATES",
        "source_types": ["Deliverable"],
        "target_types": ["ValueOutcome"],
        "properties": ["contribution_weight"],
        "defaults": {"contribution_weight": 0.5},
    },
    "CONFLICTS_WITH": {
        "type": "CONFLICTS_WITH",
        "source_types": ["Project"],
        "target_types": ["Project"],
        "properties": ["conflict_type", "severity"],
        "defaults": {"conflict_type": "resource", "severity": 0.5},
    },
    "SEQUENCES_WITH": {
        "type": "SEQUENCES_WITH",
        "source_types": ["Project"],
        "target_types": ["Project"],
        "properties": ["dependency_type", "lag_time"],
        "defaults": {"dependency_type": "finish-to-start", "lag_time": 0},
    },
    "AFFECTS": {
        "type": "AFFECTS",
        "source_types": ["StrategicRisk"],
        "target_types": ["StrategicObjective", "Project"],
        "properties": ["impact_magnitude"],
        "defaults": {"impact_magnitude": 0.5},
    },
    "MITIGATES": {
        "type": "MITIGATES",
        "source_types": ["Project"],
        "target_types": ["StrategicRisk"],
        "properties": ["mitigation_effectiveness"],
        "defaults": {"mitigation_effectiveness": 0.5},
    },
    "REALIZES_VIA": {
        "type": "REALIZES_VIA",
        "source_types": ["DecisionEvent"],
        "target_types": ["StrategicObjective", "Project"],
        "properties": ["context_snapshot"],
        "defaults": {},
    },
}


def get_object_schema(obj_type):
    return OBJECT_TYPES.get(obj_type)


def get_link_schema(link_type):
    return LINK_TYPES.get(link_type)


def list_object_types():
    return list(OBJECT_TYPES.keys())


def list_link_types():
    return list(LINK_TYPES.keys())
