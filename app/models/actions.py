from datetime import datetime, timezone
from ..models.graph import run_write, run_query


def _now():
    return datetime.now(timezone.utc).isoformat()


def _create_decision_event(action_type, rationale, expected_impact, actor,
                           target_ids, context_snapshot=None):
    now = _now()
    q = (
        "CREATE (d:DecisionEvent {id: randomUUID(), "
        "action_type: $action_type, rationale: $rationale, "
        "expected_impact: $expected_impact, actor: $actor, "
        "context_snapshot: $context_snapshot, "
        "status: 'executed', timestamp: $now, "
        "created_at: $now, updated_at: $now}) "
        "RETURN d.id AS id"
    )
    params = {
        "action_type": action_type,
        "rationale": rationale or "",
        "expected_impact": expected_impact or "",
        "actor": actor or "system",
        "context_snapshot": context_snapshot or "",
        "now": now,
    }
    result = run_write(q, params)
    return result[0]["id"] if result else None


def _link_decision_to_targets(decision_id, target_ids):
    if not target_ids:
        return
    for tid in target_ids:
        run_write(
            "MATCH (d:DecisionEvent {id: $did}) "
            "MATCH (t {id: $tid}) "
            "MERGE (d)-[:REALIZES_VIA]->(t)",
            {"did": decision_id, "tid": tid},
        )


# ─── Action 1: StrategicApprove ───────────────────────────────────

def strategic_approve(project_id, rationale, expected_impact, actor,
                      objective_ids=None):
    q_check = (
        "MATCH (p:Project {id: $pid}) "
        "OPTIONAL MATCH (p)-[:CONTRIBUTES_TO]->(so:StrategicObjective) "
        "RETURN p.status AS status, count(so) AS link_count"
    )
    check = run_query(q_check, {"pid": project_id})
    if not check:
        raise ValueError(f"Project {project_id} not found")
    if check[0]["status"] == "approved":
        raise ValueError("Project already approved")
    if check[0]["link_count"] == 0 and not objective_ids:
        raise ValueError("Project has no CONTRIBUTES_TO links")

    q = (
        "MATCH (p:Project {id: $pid}) "
        "SET p.status = 'approved', p.updated_at = $now "
        "RETURN p.id AS id"
    )
    run_write(q, {"pid": project_id, "now": _now()})

    targets = [project_id] + (objective_ids or [])
    de_id = _create_decision_event(
        "StrategicApprove", rationale, expected_impact, actor, targets,
        context_snapshot=f"Approved project {project_id}",
    )
    _link_decision_to_targets(de_id, targets)
    return {"decision_id": de_id, "project_id": project_id, "status": "approved"}


# ─── Action 2: Reprioritize ───────────────────────────────────────

def reprioritize(project_id, new_rank, rationale, actor,
                 objective_ids=None):
    q = (
        "MATCH (p:Project {id: $pid}) "
        "SET p.priority_rank = $rank, p.updated_at = $now "
        "RETURN p.id AS id"
    )
    run_write(q, {"pid": project_id, "rank": new_rank, "now": _now()})

    targets = [project_id] + (objective_ids or [])
    de_id = _create_decision_event(
        "Reprioritize", rationale,
        f"Priority changed to {new_rank}", actor, targets,
        context_snapshot=f"Reprioritized to rank {new_rank}",
    )
    _link_decision_to_targets(de_id, targets)
    return {"decision_id": de_id, "project_id": project_id, "new_rank": new_rank}


# ─── Action 3: StrategicTerminate ──────────────────────────────────

def strategic_terminate(project_id, rationale, actor, objective_ids=None):
    q_check = "MATCH (p:Project {id: $pid}) RETURN p.status AS status"
    check = run_query(q_check, {"pid": project_id})
    if not check:
        raise ValueError(f"Project {project_id} not found")

    q = (
        "MATCH (p:Project {id: $pid}) "
        "SET p.status = 'terminated', p.updated_at = $now "
        "RETURN p.id AS id"
    )
    run_write(q, {"pid": project_id, "now": _now()})

    targets = [project_id] + (objective_ids or [])
    de_id = _create_decision_event(
        "StrategicTerminate", rationale, "Project terminated", actor, targets,
        context_snapshot=f"Terminated project {project_id}",
    )
    _link_decision_to_targets(de_id, targets)
    return {"decision_id": de_id, "project_id": project_id, "status": "terminated"}


# ─── Action 4: Redirect ───────────────────────────────────────────

def redirect(project_id, new_objective_id, new_weight, rationale, actor):
    q_old = (
        "MATCH (p:Project {id: $pid})-[r:CONTRIBUTES_TO]->(so:StrategicObjective) "
        "RETURN so.id AS oid, r.weight AS old_weight"
    )
    old_links = run_query(q_old, {"pid": project_id})

    for link in old_links:
        run_write(
            "MATCH (p:Project {id: $pid})-[r:CONTRIBUTES_TO]->(so:StrategicObjective {id: $oid}) "
            "DELETE r",
            {"pid": project_id, "oid": link["oid"]},
        )

    run_write(
        "MATCH (p:Project {id: $pid}), (so:StrategicObjective {id: $oid}) "
        "CREATE (p)-[:CONTRIBUTES_TO {weight: $weight, confidence: 0.5}]->(so)",
        {"pid": project_id, "oid": new_objective_id, "weight": new_weight},
    )

    targets = [project_id, new_objective_id]
    de_id = _create_decision_event(
        "Redirect", rationale,
        f"Redirected to objective {new_objective_id} with weight {new_weight}",
        actor, targets,
        context_snapshot=f"Redirected from {len(old_links)} objectives to {new_objective_id}",
    )
    _link_decision_to_targets(de_id, targets)
    return {
        "decision_id": de_id, "project_id": project_id,
        "new_objective_id": new_objective_id, "old_links_removed": len(old_links),
    }


# ─── Action 5: CapabilityInvest ───────────────────────────────────

def capability_invest(capability_id, investment_amount, rationale,
                      actor, project_id=None):
    q = (
        "MATCH (c:OrganizationalCapability {id: $cid}) "
        "SET c.current_level = c.current_level + $delta, "
        "c.delta_gap = c.target_level - (c.current_level + $delta), "
        "c.updated_at = $now "
        "RETURN c.current_level AS new_level, c.delta_gap AS new_gap"
    )
    delta = min(investment_amount, 0.5)
    result = run_write(q, {"cid": capability_id, "delta": delta, "now": _now()})
    if not result:
        raise ValueError(f"Capability {capability_id} not found")

    targets = [capability_id]
    if project_id:
        targets.append(project_id)
    de_id = _create_decision_event(
        "CapabilityInvest", rationale,
        f"Invested {investment_amount} in capability {capability_id}",
        actor, targets,
        context_snapshot=f"New level: {result[0]['new_level']:.2f}",
    )
    _link_decision_to_targets(de_id, targets)
    return {
        "decision_id": de_id, "capability_id": capability_id,
        "new_level": result[0]["new_level"],
        "new_gap": result[0]["new_gap"],
    }


ACTION_REGISTRY = {
    "StrategicApprove": strategic_approve,
    "Reprioritize": reprioritize,
    "StrategicTerminate": strategic_terminate,
    "Redirect": redirect,
    "CapabilityInvest": capability_invest,
}
