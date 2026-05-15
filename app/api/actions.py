from flask import Blueprint, request, jsonify
from ..models.actions import (
    ACTION_REGISTRY,
    strategic_approve, reprioritize, strategic_terminate,
    redirect, capability_invest,
)

actions_bp = Blueprint("actions", __name__)


@actions_bp.route("/types", methods=["GET"])
def get_types():
    return jsonify({"types": list(ACTION_REGISTRY.keys())})


@actions_bp.route("/strategic-approve", methods=["POST"])
def action_approve():
    data = request.get_json()
    if not data or "project_id" not in data:
        return jsonify({"error": "project_id required"}), 400
    try:
        result = strategic_approve(
            project_id=data["project_id"],
            rationale=data.get("rationale", ""),
            expected_impact=data.get("expected_impact", ""),
            actor=data.get("actor", "system"),
            objective_ids=data.get("objective_ids"),
        )
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@actions_bp.route("/reprioritize", methods=["POST"])
def action_reprioritize():
    data = request.get_json()
    if not data or "project_id" not in data or "new_rank" not in data:
        return jsonify({"error": "project_id and new_rank required"}), 400
    try:
        result = reprioritize(
            project_id=data["project_id"],
            new_rank=data["new_rank"],
            rationale=data.get("rationale", ""),
            actor=data.get("actor", "system"),
            objective_ids=data.get("objective_ids"),
        )
        return jsonify(result), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@actions_bp.route("/strategic-terminate", methods=["POST"])
def action_terminate():
    data = request.get_json()
    if not data or "project_id" not in data:
        return jsonify({"error": "project_id required"}), 400
    try:
        result = strategic_terminate(
            project_id=data["project_id"],
            rationale=data.get("rationale", ""),
            actor=data.get("actor", "system"),
            objective_ids=data.get("objective_ids"),
        )
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@actions_bp.route("/redirect", methods=["POST"])
def action_redirect():
    data = request.get_json()
    required = ["project_id", "new_objective_id", "new_weight"]
    if not data or not all(k in data for k in required):
        return jsonify({"error": f"{', '.join(required)} required"}), 400
    try:
        result = redirect(
            project_id=data["project_id"],
            new_objective_id=data["new_objective_id"],
            new_weight=data["new_weight"],
            rationale=data.get("rationale", ""),
            actor=data.get("actor", "system"),
        )
        return jsonify(result), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@actions_bp.route("/capability-invest", methods=["POST"])
def action_capability_invest():
    data = request.get_json()
    required = ["capability_id", "investment_amount"]
    if not data or not all(k in data for k in required):
        return jsonify({"error": f"{', '.join(required)} required"}), 400
    try:
        result = capability_invest(
            capability_id=data["capability_id"],
            investment_amount=data["investment_amount"],
            rationale=data.get("rationale", ""),
            actor=data.get("actor", "system"),
            project_id=data.get("project_id"),
        )
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500
