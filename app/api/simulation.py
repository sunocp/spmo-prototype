import json
import random
import math
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from ..models.graph import run_query, run_write
from ..models.repository import create_object, create_link, list_objects, count_objects
from ..models.ontology import OBJECT_TYPES, LINK_TYPES
from ..services.value_functions import (
    compute_all_alignment_scores, compute_capability_gap,
    simulate_portfolio, track_value_realization,
)

simulation_bp = Blueprint("simulation", __name__)

_sim_state = {}


def _now():
    return datetime.now(timezone.utc).isoformat()


# ─── SOIM Dynamics Engine ─────────────────────────────────────────

def soim_step(sim_id, params=None):
    params = params or {}
    tau_decay = params.get("tau_decay", 0.05)
    tau_drift = params.get("tau_drift", 0.2)
    tau_fault = params.get("tau_fault", 2)

    state = _sim_state.get(sim_id, {})
    step = state.get("step", 0) + 1

    decay_q = (
        "MATCH (:Project)-[r:CONTRIBUTES_TO]->(:StrategicObjective) "
        "SET r.confidence = CASE "
        "WHEN r.confidence - $decay > 0.1 THEN r.confidence - $decay "
        "ELSE 0.1 END "
        "RETURN count(r) AS cnt"
    )
    decay_result = run_write(decay_q, {"decay": tau_decay})

    drift_result = []
    if random.random() < tau_drift:
        objectives = list_objects("StrategicObjective")
        if objectives:
            obj = random.choice(objectives)
            delta = random.uniform(-0.3, 0.3)
            run_write(
                "MATCH (so:StrategicObjective {id: $id}) "
                "SET so.priority = CASE "
                "WHEN so.priority + $delta > 0 AND so.priority + $delta < 1 "
                "THEN so.priority + $delta "
                "ELSE so.priority END",
                {"id": obj["id"], "delta": delta},
            )
            drift_result.append({"objective_id": obj["id"], "priority_delta": round(delta, 4)})

    fault_result = []
    active_projects = [p for p in list_objects("Project") if p.get("status") in ("active", "approved")]
    for proj in active_projects:
        if random.random() < 0.1:
            spent_delta = random.uniform(0.02, 0.08) * (proj.get("budget", 1) or 1)
            run_write(
                "MATCH (p:Project {id: $id}) SET p.spent = p.spent + $delta",
                {"id": proj["id"], "delta": spent_delta},
            )
            fault_result.append({"project_id": proj["id"], "spent_delta": round(spent_delta, 2)})

    alignment = compute_all_alignment_scores()
    capabilities = compute_capability_gap()

    state["step"] = step
    state["alignment_history"] = state.get("alignment_history", [])
    state["alignment_history"].append(alignment["global_score"])
    _sim_state[sim_id] = state

    return {
        "sim_id": sim_id, "step": step,
        "soim": {
            "semantic_decay": {"links_decayed": decay_result[0]["cnt"] if decay_result else 0, "tau_decay": tau_decay},
            "dynamic_drift": {"drift_events": drift_result, "tau_drift": tau_drift},
            "decision_fault": {"budget_events": fault_result, "tau_fault": tau_fault},
        },
        "current_scores": {
            "global_alignment": alignment["global_score"],
            "avg_capability_gap": capabilities["avg_gap"],
        },
        "alignment_history": state["alignment_history"],
    }


# ─── Scenario Initialization ──────────────────────────────────────

SCENARIO_TEMPLATES = {
    "enterprise": {
        "name": "Enterprise (Tech Company)",
        "description": "High competition, fast drift, short cycles",
        "objectives": [
            {"name": "Market Leadership", "priority": 0.9, "target_metric": "market_share_30pct"},
            {"name": "Customer Experience Excellence", "priority": 0.8, "target_metric": "nps_80"},
            {"name": "Operational Efficiency", "priority": 0.7, "target_metric": "cost_reduction_20pct"},
            {"name": "Innovation Pipeline", "priority": 0.85, "target_metric": "3_new_products"},
        ],
        "capabilities": [
            {"name": "Data Analytics Platform", "current_level": 0.4, "target_level": 0.9},
            {"name": "Cloud Infrastructure", "current_level": 0.6, "target_level": 0.95},
            {"name": "DevOps Maturity", "current_level": 0.3, "target_level": 0.8},
            {"name": "Customer Intelligence", "current_level": 0.2, "target_level": 0.85},
        ],
        "projects": [
            {"name": "Data Lake Migration", "budget": 500000, "ntcp_novelty": "platform", "ntcp_technology": "high-tech"},
            {"name": "Customer 360 Platform", "budget": 350000, "ntcp_novelty": "derivative", "ntcp_technology": "medium-tech"},
            {"name": "AI Recommendation Engine", "budget": 200000, "ntcp_novelty": "breakthrough", "ntcp_technology": "super-high-tech"},
            {"name": "Process Automation Suite", "budget": 150000, "ntcp_novelty": "derivative", "ntcp_technology": "low-tech"},
            {"name": "Mobile App Redesign", "budget": 100000, "ntcp_novelty": "platform", "ntcp_technology": "medium-tech"},
        ],
        "links": [
            {"project": 0, "objective": 0, "weight": 0.8, "confidence": 0.9},
            {"project": 0, "objective": 2, "weight": 0.5, "confidence": 0.7},
            {"project": 1, "objective": 1, "weight": 0.9, "confidence": 0.85},
            {"project": 1, "objective": 3, "weight": 0.4, "confidence": 0.6},
            {"project": 2, "objective": 1, "weight": 0.7, "confidence": 0.8},
            {"project": 2, "objective": 3, "weight": 0.6, "confidence": 0.7},
            {"project": 3, "objective": 2, "weight": 0.8, "confidence": 0.9},
            {"project": 4, "objective": 1, "weight": 0.6, "confidence": 0.8},
        ],
    },
    "government": {
        "name": "Government Agency",
        "description": "Multi-stakeholder, compliance-heavy, slow cycles",
        "objectives": [
            {"name": "Public Service Digital Transformation", "priority": 0.9, "target_metric": "digitize_80pct_services"},
            {"name": "Citizen Trust & Transparency", "priority": 0.85, "target_metric": "trust_index_75"},
            {"name": "National Security Readiness", "priority": 0.95, "target_metric": "readiness_level_5"},
            {"name": "Infrastructure Resilience", "priority": 0.8, "target_metric": "uptime_99_9pct"},
        ],
        "capabilities": [
            {"name": "Cybersecurity Framework", "current_level": 0.5, "target_level": 0.95},
            {"name": "Inter-agency Data Sharing", "current_level": 0.2, "target_level": 0.8},
            {"name": "Digital Identity Platform", "current_level": 0.3, "target_level": 0.9},
        ],
        "projects": [
            {"name": "Unified Citizen Portal", "budget": 800000, "ntcp_novelty": "platform", "ntcp_technology": "medium-tech"},
            {"name": "Zero Trust Network", "budget": 600000, "ntcp_novelty": "platform", "ntcp_technology": "high-tech"},
            {"name": "Data Integration Hub", "budget": 400000, "ntcp_novelty": "derivative", "ntcp_technology": "medium-tech"},
            {"name": "Emergency Response System", "budget": 300000, "ntcp_novelty": "breakthrough", "ntcp_technology": "high-tech"},
        ],
        "links": [
            {"project": 0, "objective": 0, "weight": 0.9, "confidence": 0.9},
            {"project": 0, "objective": 1, "weight": 0.7, "confidence": 0.8},
            {"project": 1, "objective": 2, "weight": 0.95, "confidence": 0.95},
            {"project": 1, "objective": 3, "weight": 0.8, "confidence": 0.85},
            {"project": 2, "objective": 0, "weight": 0.6, "confidence": 0.7},
            {"project": 2, "objective": 2, "weight": 0.5, "confidence": 0.6},
            {"project": 3, "objective": 3, "weight": 0.9, "confidence": 0.9},
        ],
    },
    "nonprofit": {
        "name": "Non-profit Organization",
        "description": "Value-driven, resource-constrained, long cycles",
        "objectives": [
            {"name": "Community Impact Maximization", "priority": 0.95, "target_metric": "beneficiaries_100k"},
            {"name": "Donor Engagement & Retention", "priority": 0.8, "target_metric": "retention_rate_85pct"},
            {"name": "Program Effectiveness", "priority": 0.9, "target_metric": "outcome_score_90"},
            {"name": "Volunteer Mobilization", "priority": 0.7, "target_metric": "active_volunteers_500"},
        ],
        "capabilities": [
            {"name": "Impact Measurement", "current_level": 0.3, "target_level": 0.85},
            {"name": "Digital Outreach", "current_level": 0.2, "target_level": 0.7},
            {"name": "Grant Management System", "current_level": 0.4, "target_level": 0.8},
        ],
        "projects": [
            {"name": "Impact Dashboard", "budget": 50000, "ntcp_novelty": "platform", "ntcp_technology": "low-tech"},
            {"name": "Donor CRM Upgrade", "budget": 30000, "ntcp_novelty": "derivative", "ntcp_technology": "low-tech"},
            {"name": "Community Platform", "budget": 40000, "ntcp_novelty": "platform", "ntcp_technology": "medium-tech"},
            {"name": "Volunteer Portal", "budget": 20000, "ntcp_novelty": "derivative", "ntcp_technology": "low-tech"},
        ],
        "links": [
            {"project": 0, "objective": 2, "weight": 0.9, "confidence": 0.85},
            {"project": 0, "objective": 0, "weight": 0.7, "confidence": 0.8},
            {"project": 1, "objective": 1, "weight": 0.85, "confidence": 0.9},
            {"project": 2, "objective": 0, "weight": 0.8, "confidence": 0.85},
            {"project": 2, "objective": 3, "weight": 0.4, "confidence": 0.6},
            {"project": 3, "objective": 3, "weight": 0.9, "confidence": 0.9},
        ],
    },
}


def init_scenario(scenario_key):
    template = SCENARIO_TEMPLATES.get(scenario_key)
    if not template:
        raise ValueError(f"Unknown scenario: {scenario_key}")

    run_write("MATCH (n) DETACH DELETE n")

    obj_ids = []
    for obj in template["objectives"]:
        oid = create_object("StrategicObjective", {
            "name": obj["name"], "priority": obj["priority"],
            "target_metric": obj.get("target_metric", ""),
        })
        obj_ids.append(oid)

    cap_ids = []
    for cap in template["capabilities"]:
        cid = create_object("OrganizationalCapability", {
            "name": cap["name"], "current_level": cap["current_level"],
            "target_level": cap["target_level"],
            "delta_gap": round(cap["target_level"] - cap["current_level"], 2),
        })
        cap_ids.append(cid)

    proj_ids = []
    for proj in template["projects"]:
        pid = create_object("Project", {
            "name": proj["name"], "budget": proj["budget"],
            "ntcp_novelty": proj.get("ntcp_novelty", "platform"),
            "ntcp_technology": proj.get("ntcp_technology", "medium-tech"),
        })
        proj_ids.append(pid)

    for link in template["links"]:
        create_link(
            "CONTRIBUTES_TO", "Project", proj_ids[link["project"]],
            "StrategicObjective", obj_ids[link["objective"]],
            {"weight": link["weight"], "confidence": link["confidence"]},
        )

    sim_id = f"sim_{scenario_key}_{int(datetime.now(timezone.utc).timestamp())}"
    _sim_state[sim_id] = {
        "scenario": scenario_key, "step": 0,
        "alignment_history": [],
        "template_name": template["name"],
    }
    return {
        "sim_id": sim_id,
        "scenario": scenario_key,
        "name": template["name"],
        "created": {
            "objectives": len(obj_ids),
            "capabilities": len(cap_ids),
            "projects": len(proj_ids),
            "links": len(template["links"]),
        },
    }


# ─── Comparison Engine ─────────────────────────────────────────────

def run_comparison(sim_id, steps=10):
    results = {"no_spmo": [], "spmo_only": [], "spmo_ai": []}

    alignment_base = compute_all_alignment_scores()["global_score"]
    for condition in results:
        score = alignment_base
        history = []
        for i in range(steps):
            if condition == "no_spmo":
                score += random.uniform(-0.08, 0.03)
                score = max(0, min(1, score))
            elif condition == "spmo_only":
                score += random.uniform(-0.03, 0.04)
                score = max(0, min(1, score))
            else:
                score += random.uniform(-0.01, 0.05)
                score = max(0, min(1, score))
            history.append(round(score, 4))
        results[condition] = history
    return {"sim_id": sim_id, "steps": steps, "conditions": results}


# ─── API Routes ────────────────────────────────────────────────────

@simulation_bp.route("/scenarios", methods=["GET"])
def list_scenarios():
    scenarios = []
    for key, tmpl in SCENARIO_TEMPLATES.items():
        scenarios.append({
            "key": key, "name": tmpl["name"], "description": tmpl["description"],
            "objectives": len(tmpl["objectives"]),
            "projects": len(tmpl["projects"]),
        })
    return jsonify(scenarios)


@simulation_bp.route("/init", methods=["POST"])
def init():
    data = request.get_json() or {}
    scenario = data.get("scenario", "enterprise")
    try:
        result = init_scenario(scenario)
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@simulation_bp.route("/step", methods=["POST"])
def step():
    data = request.get_json() or {}
    sim_id = data.get("sim_id")
    if not sim_id or sim_id not in _sim_state:
        return jsonify({"error": "Invalid sim_id. Initialize first."}), 400
    params = data.get("params", {})
    try:
        result = soim_step(sim_id, params)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@simulation_bp.route("/run", methods=["POST"])
def run_multi_step():
    data = request.get_json() or {}
    sim_id = data.get("sim_id")
    steps = data.get("steps", 5)
    params = data.get("params", {})
    if not sim_id or sim_id not in _sim_state:
        return jsonify({"error": "Invalid sim_id"}), 400
    results = []
    for _ in range(steps):
        result = soim_step(sim_id, params)
        results.append(result)
    return jsonify({"sim_id": sim_id, "total_steps": len(results), "results": results})


@simulation_bp.route("/status", methods=["GET"])
def status():
    sim_id = request.args.get("sim_id")
    if not sim_id or sim_id not in _sim_state:
        return jsonify({"active_simulations": list(_sim_state.keys())})
    return jsonify(_sim_state[sim_id])


@simulation_bp.route("/compare", methods=["POST"])
def compare():
    data = request.get_json() or {}
    sim_id = data.get("sim_id")
    steps = data.get("steps", 10)
    if not sim_id:
        sim_id = list(_sim_state.keys())[0] if _sim_state else None
    if not sim_id:
        return jsonify({"error": "No active simulation"}), 400
    result = run_comparison(sim_id, steps)
    return jsonify(result)
