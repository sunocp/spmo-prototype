from flask import Blueprint, jsonify, request
from ..services.value_functions import (
    compute_alignment_score, compute_all_alignment_scores,
    compute_capability_gap,
    simulate_portfolio,
    track_value_realization,
)

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/alignment-score", methods=["GET"])
def alignment_score():
    objective_id = request.args.get("objective_id")
    if objective_id:
        result = compute_alignment_score(objective_id)
    else:
        result = compute_all_alignment_scores()
    if not result:
        return jsonify({"error": "Not found"}), 404
    return jsonify(result)


@analytics_bp.route("/capability-gap", methods=["GET"])
def capability_gap():
    capability_id = request.args.get("capability_id")
    result = compute_capability_gap(capability_id)
    if not result:
        return jsonify({"error": "Not found"}), 404
    return jsonify(result)


@analytics_bp.route("/portfolio-simulation", methods=["POST"])
def portfolio_simulation():
    data = request.get_json() or {}
    scenario = data.get("scenario", "baseline")
    params = data.get("params", {})
    result = simulate_portfolio(scenario, params)
    return jsonify(result)


@analytics_bp.route("/value-realization", methods=["GET"])
def value_realization():
    outcome_id = request.args.get("outcome_id")
    result = track_value_realization(outcome_id)
    if not result:
        return jsonify({"error": "Not found"}), 404
    return jsonify(result)


@analytics_bp.route("/dashboard", methods=["GET"])
def dashboard():
    alignment = compute_all_alignment_scores()
    capabilities = compute_capability_gap()
    realization = track_value_realization()
    return jsonify({
        "alignment": alignment,
        "capabilities": capabilities,
        "realization": realization,
    })
