from .graph import run_query, run_write
from .ontology import OBJECT_TYPES, LINK_TYPES


def _now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


def _validate_props(schema, data):
    cleaned = {}
    allowed = schema.get("properties", [])
    defaults = schema.get("defaults", {})
    for key in allowed:
        if key in ("created_at", "updated_at"):
            continue
        if key in data:
            cleaned[key] = data[key]
        elif key in defaults:
            cleaned[key] = defaults[key]
    return cleaned


# ─── Object Primitives ────────────────────────────────────────────────

def create_object(obj_type, props):
    schema = OBJECT_TYPES.get(obj_type)
    if not schema:
        raise ValueError(f"Unknown object type: {obj_type}")
    cleaned = _validate_props(schema, props)
    now = _now()
    cleaned["created_at"] = now
    cleaned["updated_at"] = now
    set_clauses = ", ".join(f"n.{k} = ${k}" for k in cleaned)
    q = f"CREATE (n:{obj_type} {{id: randomUUID()}}) SET {set_clauses} RETURN n.id AS id"
    result = run_write(q, cleaned)
    return result[0]["id"] if result else None


def get_object(obj_type, obj_id):
    q = f"MATCH (n:{obj_type} {{id: $id}}) RETURN n"
    result = run_query(q, {"id": obj_id})
    if result:
        return dict(result[0]["n"])
    return None


def update_object(obj_type, obj_id, props):
    schema = OBJECT_TYPES.get(obj_type)
    if not schema:
        raise ValueError(f"Unknown object type: {obj_type}")
    allowed = set(schema["properties"]) - {"created_at"}
    cleaned = {k: v for k, v in props.items() if k in allowed}
    cleaned["updated_at"] = _now()
    if not cleaned:
        return False
    set_clauses = ", ".join(f"n.{k} = ${k}" for k in cleaned)
    cleaned["id"] = obj_id
    q = f"MATCH (n:{obj_type} {{id: $id}}) SET {set_clauses} RETURN n"
    result = run_write(q, cleaned)
    return bool(result)


def delete_object(obj_type, obj_id):
    q = f"MATCH (n:{obj_type} {{id: $id}}) DETACH DELETE n RETURN count(n) AS deleted"
    result = run_write(q, {"id": obj_id})
    return result[0]["deleted"] > 0 if result else False


def list_objects(obj_type, limit=100, offset=0):
    q = f"MATCH (n:{obj_type}) RETURN n ORDER BY n.created_at DESC SKIP $skip LIMIT $limit"
    result = run_query(q, {"skip": offset, "limit": limit})
    return [dict(r["n"]) for r in result]


def count_objects(obj_type):
    q = f"MATCH (n:{obj_type}) RETURN count(n) AS cnt"
    result = run_query(q)
    return result[0]["cnt"] if result else 0


def find_object_by_name(obj_type, name):
    q = f"MATCH (n:{obj_type}) WHERE n.name CONTAINS $name RETURN n SKIP 0 LIMIT 20"
    result = run_query(q, {"name": name})
    return [dict(r["n"]) for r in result]


# ─── Link Primitives ──────────────────────────────────────────────────

def create_link(link_type, source_type, source_id, target_type, target_id, props=None):
    schema = LINK_TYPES.get(link_type)
    if not schema:
        raise ValueError(f"Unknown link type: {link_type}")
    if source_type not in schema["source_types"]:
        raise ValueError(f"Invalid source type {source_type} for {link_type}")
    if target_type not in schema["target_types"]:
        raise ValueError(f"Invalid target type {target_type} for {link_type}")
    cleaned = {}
    defaults = schema.get("defaults", {})
    for key in schema.get("properties", []):
        if props and key in props:
            cleaned[key] = props[key]
        elif key in defaults:
            cleaned[key] = defaults[key]
    set_clauses = ", ".join(f"r.{k} = ${k}" for k in cleaned) if cleaned else ""
    set_part = f" SET {set_clauses}" if set_clauses else ""
    cleaned["source_id"] = source_id
    cleaned["target_id"] = target_id
    q = (
        f"MATCH (s:{source_type} {{id: $source_id}}), "
        f"(t:{target_type} {{id: $target_id}}) "
        f"CREATE (s)-[r:{link_type}]->(t)"
        f"{set_part} RETURN type(r) AS type, id(r) AS rel_id"
    )
    result = run_write(q, cleaned)
    return result[0] if result else None


def get_link(link_type, source_id, target_id):
    q = (
        f"MATCH (s {{id: $source_id}})-[r:{link_type}]->(t {{id: $target_id}}) "
        f"RETURN type(r) AS type, properties(r) AS props, "
        f"labels(s)[0] AS source_type, s.id AS source_id, s.name AS source_name, "
        f"labels(t)[0] AS target_type, t.id AS target_id, t.name AS target_name"
    )
    result = run_query(q, {"source_id": source_id, "target_id": target_id})
    return result[0] if result else None


def update_link(link_type, source_id, target_id, props):
    schema = LINK_TYPES.get(link_type)
    if not schema:
        raise ValueError(f"Unknown link type: {link_type}")
    allowed = set(schema.get("properties", []))
    cleaned = {k: v for k, v in props.items() if k in allowed}
    if not cleaned:
        return False
    set_clauses = ", ".join(f"r.{k} = ${k}" for k in cleaned)
    cleaned["source_id"] = source_id
    cleaned["target_id"] = target_id
    q = (
        f"MATCH (s {{id: $source_id}})-[r:{link_type}]->(t {{id: $target_id}}) "
        f"SET {set_clauses} RETURN type(r) AS type"
    )
    result = run_write(q, cleaned)
    return bool(result)


def delete_link(link_type, source_id, target_id):
    q = (
        f"MATCH (s {{id: $source_id}})-[r:{link_type}]->(t {{id: $target_id}}) "
        f"DELETE r RETURN count(r) AS deleted"
    )
    result = run_write(q, {"source_id": source_id, "target_id": target_id})
    return result[0]["deleted"] > 0 if result else False


def list_links(link_type, limit=100, offset=0):
    q = (
        f"MATCH (s)-[r:{link_type}]->(t) "
        f"RETURN type(r) AS type, properties(r) AS props, "
        f"labels(s)[0] AS source_type, s.id AS source_id, s.name AS source_name, "
        f"labels(t)[0] AS target_type, t.id AS target_id, t.name AS target_name "
        f"SKIP $skip LIMIT $limit"
    )
    return run_query(q, {"skip": offset, "limit": limit})


def count_links(link_type):
    q = f"MATCH ()-[r:{link_type}]->() RETURN count(r) AS cnt"
    result = run_query(q)
    return result[0]["cnt"] if result else 0


def get_links_for_node(node_id, direction="both", limit=50):
    if direction == "outgoing":
        q = (
            "MATCH (s {id: $id})-[r]->(t) "
            "RETURN type(r) AS type, properties(r) AS props, "
            "labels(s)[0] AS source_type, s.id AS source_id, s.name AS source_name, "
            "labels(t)[0] AS target_type, t.id AS target_id, t.name AS target_name "
            "LIMIT $limit"
        )
    elif direction == "incoming":
        q = (
            "MATCH (s)-[r]->(t {id: $id}) "
            "RETURN type(r) AS type, properties(r) AS props, "
            "labels(s)[0] AS source_type, s.id AS source_id, s.name AS source_name, "
            "labels(t)[0] AS target_type, t.id AS target_id, t.name AS target_name "
            "LIMIT $limit"
        )
    else:
        q = (
            "MATCH (s {id: $id})-[r]-(t) "
            "RETURN type(r) AS type, properties(r) AS props, "
            "labels(s)[0] AS source_type, s.id AS source_id, s.name AS source_name, "
            "labels(t)[0] AS target_type, t.id AS target_id, t.name AS target_name "
            "LIMIT $limit"
        )
    return run_query(q, {"id": node_id, "limit": limit})


# ─── Graph Traversal Primitives ──────────────────────────────────────

def get_full_graph(limit=500):
    q = (
        "MATCH (n) WHERE n.name IS NOT NULL "
        "RETURN labels(n)[0] AS type, n.id AS id, n.name AS name, "
        "properties(n) AS props "
        "LIMIT $limit"
    )
    nodes = run_query(q, {"limit": limit})
    q2 = (
        "MATCH (s)-[r]->(t) WHERE s.name IS NOT NULL AND t.name IS NOT NULL "
        "RETURN type(r) AS type, properties(r) AS props, "
        "s.id AS source_id, t.id AS target_id "
        "LIMIT $limit"
    )
    edges = run_query(q2, {"limit": limit * 3})
    return {"nodes": nodes, "edges": edges}


def get_subgraph(node_id, depth=2, limit=200):
    q = (
        "MATCH path = (n {id: $id})-[*1.." + str(depth) + "]-(m) "
        "UNWIND nodes(path) AS node "
        "WITH DISTINCT node "
        "WHERE node.name IS NOT NULL "
        "RETURN labels(node)[0] AS type, node.id AS id, node.name AS name, "
        "properties(node) AS props "
        "LIMIT $limit"
    )
    nodes = run_query(q, {"id": node_id, "limit": limit})
    node_ids = [n["id"] for n in nodes]
    if not node_ids:
        return {"nodes": [], "edges": []}
    q2 = (
        "MATCH (s)-[r]->(t) "
        "WHERE s.id IN $ids AND t.id IN $ids "
        "AND s.name IS NOT NULL AND t.name IS NOT NULL "
        "RETURN type(r) AS type, properties(r) AS props, "
        "s.id AS source_id, t.id AS target_id"
    )
    edges = run_query(q2, {"ids": node_ids})
    return {"nodes": nodes, "edges": edges}


def get_object_with_neighbors(obj_type, obj_id, depth=1):
    q = f"MATCH (n:{obj_type} {{id: $id}}) RETURN n"
    result = run_query(q, {"id": obj_id})
    if not result:
        return None
    obj = dict(result[0]["n"])
    obj["_links"] = get_links_for_node(obj_id, "both", 50)
    return obj


def get_shortest_path(source_id, target_id, max_depth=5):
    q = (
        "MATCH path = shortestPath((s {id: $sid})-[*.."
        + str(max_depth)
        + "]-(t {id: $tid})) "
        "UNWIND relationships(path) AS r "
        "RETURN [n IN nodes(path) | {type: labels(n)[0], id: n.id, name: n.name}] AS nodes, "
        "[r IN relationships(path) | {type: type(r), props: properties(r)}] AS rels"
    )
    result = run_query(q, {"sid": source_id, "tid": target_id})
    return result[0] if result else None
