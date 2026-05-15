from flask import Blueprint, request, jsonify
from ..models.repository import (
    create_link, get_link, update_link, delete_link,
    list_links, count_links, get_links_for_node,
    get_full_graph, get_subgraph, get_shortest_path,
)
from ..models.ontology import LINK_TYPES, list_link_types, get_link_schema

links_bp = Blueprint("links", __name__)


@links_bp.route("/types", methods=["GET"])
def get_types():
    return jsonify({"types": list_link_types()})


@links_bp.route("/types/<link_type>/schema", methods=["GET"])
def get_schema(link_type):
    schema = get_link_schema(link_type)
    if not schema:
        return jsonify({"error": f"Unknown type: {link_type}"}), 404
    return jsonify({
        "type": link_type,
        "source_types": schema["source_types"],
        "target_types": schema["target_types"],
        "properties": schema["properties"],
        "defaults": schema["defaults"],
    })


@links_bp.route("/<link_type>", methods=["GET"])
def list_all(link_type):
    if link_type not in LINK_TYPES:
        return jsonify({"error": f"Unknown type: {link_type}"}), 404
    limit = request.args.get("limit", 100, type=int)
    offset = request.args.get("offset", 0, type=int)
    items = list_links(link_type, limit, offset)
    total = count_links(link_type)
    return jsonify({"type": link_type, "total": total, "items": items})


@links_bp.route("/<link_type>", methods=["POST"])
def create(link_type):
    if link_type not in LINK_TYPES:
        return jsonify({"error": f"Unknown type: {link_type}"}), 404
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    source_type = data.get("source_type")
    source_id = data.get("source_id")
    target_type = data.get("target_type")
    target_id = data.get("target_id")
    if not all([source_type, source_id, target_type, target_id]):
        return jsonify({"error": "source_type, source_id, target_type, target_id required"}), 400
    try:
        result = create_link(
            link_type, source_type, source_id, target_type, target_id,
            data.get("props", {}),
        )
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@links_bp.route("/<link_type>", methods=["PUT"])
def update(link_type):
    if link_type not in LINK_TYPES:
        return jsonify({"error": f"Unknown type: {link_type}"}), 404
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    source_id = data.get("source_id")
    target_id = data.get("target_id")
    if not all([source_id, target_id]):
        return jsonify({"error": "source_id and target_id required"}), 400
    ok = update_link(link_type, source_id, target_id, data.get("props", {}))
    if not ok:
        return jsonify({"error": "Not found or no changes"}), 404
    result = get_link(link_type, source_id, target_id)
    return jsonify(result)


@links_bp.route("/<link_type>", methods=["DELETE"])
def delete(link_type):
    if link_type not in LINK_TYPES:
        return jsonify({"error": f"Unknown type: {link_type}"}), 404
    data = request.get_json() or {}
    source_id = data.get("source_id") or request.args.get("source_id")
    target_id = data.get("target_id") or request.args.get("target_id")
    if not all([source_id, target_id]):
        return jsonify({"error": "source_id and target_id required"}), 400
    ok = delete_link(link_type, source_id, target_id)
    if not ok:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"deleted": True}), 200


@links_bp.route("/node/<node_id>", methods=["GET"])
def node_links(node_id):
    direction = request.args.get("direction", "both")
    limit = request.args.get("limit", 50, type=int)
    items = get_links_for_node(node_id, direction, limit)
    return jsonify({"node_id": node_id, "direction": direction, "items": items})


@links_bp.route("/graph", methods=["GET"])
def full_graph():
    limit = request.args.get("limit", 500, type=int)
    graph = get_full_graph(limit)
    return jsonify(graph)


@links_bp.route("/subgraph/<node_id>", methods=["GET"])
def subgraph(node_id):
    depth = request.args.get("depth", 2, type=int)
    limit = request.args.get("limit", 200, type=int)
    graph = get_subgraph(node_id, depth, limit)
    return jsonify(graph)


@links_bp.route("/path", methods=["GET"])
def shortest_path():
    source_id = request.args.get("source_id")
    target_id = request.args.get("target_id")
    if not all([source_id, target_id]):
        return jsonify({"error": "source_id and target_id required"}), 400
    path = get_shortest_path(source_id, target_id)
    if not path:
        return jsonify({"error": "No path found"}), 404
    return jsonify(path)


@links_bp.route("/stats", methods=["GET"])
def stats():
    result = {}
    for t in LINK_TYPES:
        result[t] = count_links(t)
    return jsonify(result)
