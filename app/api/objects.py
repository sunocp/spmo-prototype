from flask import Blueprint, request, jsonify
from ..models.repository import (
    create_object, get_object, update_object, delete_object,
    list_objects, count_objects, find_object_by_name,
    get_object_with_neighbors,
)
from ..models.ontology import OBJECT_TYPES, list_object_types, get_object_schema

objects_bp = Blueprint("objects", __name__)


@objects_bp.route("/types", methods=["GET"])
def get_types():
    return jsonify({"types": list_object_types()})


@objects_bp.route("/types/<obj_type>/schema", methods=["GET"])
def get_schema(obj_type):
    schema = get_object_schema(obj_type)
    if not schema:
        return jsonify({"error": f"Unknown type: {obj_type}"}), 404
    return jsonify({
        "type": obj_type,
        "properties": schema["properties"],
        "required": schema["required"],
        "defaults": schema["defaults"],
    })


@objects_bp.route("/<obj_type>", methods=["GET"])
def list_all(obj_type):
    if obj_type not in OBJECT_TYPES:
        return jsonify({"error": f"Unknown type: {obj_type}"}), 404
    limit = request.args.get("limit", 100, type=int)
    offset = request.args.get("offset", 0, type=int)
    search = request.args.get("search", "")
    if search:
        items = find_object_by_name(obj_type, search)
    else:
        items = list_objects(obj_type, limit, offset)
    total = count_objects(obj_type)
    return jsonify({"type": obj_type, "total": total, "items": items})


@objects_bp.route("/<obj_type>/<obj_id>", methods=["GET"])
def get_one(obj_type, obj_id):
    if obj_type not in OBJECT_TYPES:
        return jsonify({"error": f"Unknown type: {obj_type}"}), 404
    detail = request.args.get("detail", "false").lower() == "true"
    if detail:
        obj = get_object_with_neighbors(obj_type, obj_id)
    else:
        obj = get_object(obj_type, obj_id)
    if not obj:
        return jsonify({"error": "Not found"}), 404
    return jsonify(obj)


@objects_bp.route("/<obj_type>", methods=["POST"])
def create(obj_type):
    if obj_type not in OBJECT_TYPES:
        return jsonify({"error": f"Unknown type: {obj_type}"}), 404
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    schema = OBJECT_TYPES[obj_type]
    for req in schema["required"]:
        if req not in data:
            return jsonify({"error": f"Missing required field: {req}"}), 400
    try:
        obj_id = create_object(obj_type, data)
        return jsonify({"id": obj_id, "type": obj_type}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@objects_bp.route("/<obj_type>/<obj_id>", methods=["PUT"])
def update(obj_type, obj_id):
    if obj_type not in OBJECT_TYPES:
        return jsonify({"error": f"Unknown type: {obj_type}"}), 404
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    try:
        ok = update_object(obj_type, obj_id, data)
        if not ok:
            return jsonify({"error": "Not found or no changes"}), 404
        obj = get_object(obj_type, obj_id)
        return jsonify(obj)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@objects_bp.route("/<obj_type>/<obj_id>", methods=["DELETE"])
def delete(obj_type, obj_id):
    if obj_type not in OBJECT_TYPES:
        return jsonify({"error": f"Unknown type: {obj_type}"}), 404
    ok = delete_object(obj_type, obj_id)
    if not ok:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"deleted": obj_id}), 200


@objects_bp.route("/stats", methods=["GET"])
def stats():
    result = {}
    for t in OBJECT_TYPES:
        result[t] = count_objects(t)
    return jsonify(result)
