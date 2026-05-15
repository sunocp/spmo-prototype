from ..models.graph import run_query
import math


# ─── Value Function 1: StrategicAlignmentScore ──────────────────────

def compute_alignment_score(objective_id=None):
    if objective_id:
        q = (
            "MATCH (so:StrategicObjective {id: $oid})<-[r:CONTRIBUTES_TO]-(p:Project) "
            "WHERE p.status = 'active' OR p.status = 'approved' "
            "RETURN so.id AS objective_id, so.name AS objective_name, "
            "so.priority AS priority, "
            "sum(r.weight * r.confidence) AS raw_score, "
            "count(p) AS contributing_projects, "
            "so.current_achievement AS current_achievement"
        )
        result = run_query(q, {"oid": objective_id})
        if not result:
            return None
        r = result[0]
        raw = r["raw_score"] or 0
        capped = min(raw / max(r["contributing_projects"], 1), 1.0)
        weighted = capped * (r["priority"] or 0.5)
        return {
            "objective_id": r["objective_id"],
            "objective_name": r["objective_name"],
            "raw_score": round(raw, 4),
            "normalized_score": round(capped, 4),
            "weighted_score": round(weighted, 4),
            "contributing_projects": r["contributing_projects"],
            "current_achievement": r["current_achievement"],
            "alignment_gap": round(max(0, 1.0 - capped), 4),
        }
    else:
        q = (
            "MATCH (so:StrategicObjective)<-[r:CONTRIBUTES_TO]-(p:Project) "
            "WHERE p.status = 'active' OR p.status = 'approved' "
            "WITH so, sum(r.weight * r.confidence) AS raw_score, "
            "count(p) AS cnt, so.priority AS priority "
            "RETURN avg(CASE WHEN cnt > 0 "
            "THEN CASE WHEN toFloat(raw_score) / toFloat(cnt) > 1.0 THEN 1.0 ELSE toFloat(raw_score) / toFloat(cnt) END * coalesce(priority, 0.5) "
            "ELSE 0 END) AS global_score, "
            "count(DISTINCT so) AS total_objectives, "
            "sum(cnt) AS total_links"
        )
        result = run_query(q)
        if not result:
            return {"global_score": 0, "total_objectives": 0, "total_links": 0}
        r = result[0]
        return {
            "global_score": round(r["global_score"] or 0, 4),
            "total_objectives": r["total_objectives"],
            "total_links": r["total_links"],
        }


def compute_all_alignment_scores():
    q = (
        "MATCH (so:StrategicObjective) "
        "OPTIONAL MATCH (so)<-[r:CONTRIBUTES_TO]-(p:Project) "
        "WHERE p.status = 'active' OR p.status = 'approved' "
        "WITH so, sum(r.weight * r.confidence) AS raw_score, "
        "count(p) AS cnt, so.priority AS priority, so.name AS name "
        "RETURN so.id AS id, name, priority, raw_score, cnt, "
        "CASE WHEN cnt > 0 THEN CASE WHEN toFloat(raw_score) / toFloat(cnt) > 1.0 THEN 1.0 ELSE toFloat(raw_score) / toFloat(cnt) END "
        "ELSE 0 END AS normalized "
        "ORDER BY priority DESC"
    )
    results = run_query(q)
    scores = []
    for r in results:
        n = r["normalized"] or 0
        p = r["priority"] or 0.5
        scores.append({
            "objective_id": r["id"],
            "objective_name": r["name"],
            "priority": p,
            "raw_score": round(r["raw_score"] or 0, 4),
            "normalized_score": round(n, 4),
            "weighted_score": round(n * p, 4),
            "contributing_projects": r["cnt"],
            "alignment_gap": round(max(0, 1.0 - n), 4),
        })
    global_score = sum(s["weighted_score"] for s in scores) / max(len(scores), 1)
    return {
        "global_score": round(global_score, 4),
        "objectives": scores,
        "total_objectives": len(scores),
    }


# ─── Value Function 2: CapabilityGapAnalysis ───────────────────────

def compute_capability_gap(capability_id=None):
    if capability_id:
        q = (
            "MATCH (c:OrganizationalCapability {id: $cid}) "
            "RETURN c.id AS id, c.name AS name, "
            "c.current_level AS current, c.target_level AS target, "
            "c.delta_gap AS gap, c.category AS category"
        )
        result = run_query(q, {"cid": capability_id})
        return result[0] if result else None
    else:
        q = (
            "MATCH (c:OrganizationalCapability) "
            "RETURN c.id AS id, c.name AS name, "
            "c.current_level AS current, c.target_level AS target, "
            "c.delta_gap AS gap, c.category AS category "
            "ORDER BY c.delta_gap DESC"
        )
        results = run_query(q)
        gaps = [r["gap"] or 0 for r in results]
        return {
            "total_capabilities": len(results),
            "avg_gap": round(sum(gaps) / max(len(gaps), 1), 4),
            "max_gap": round(max(gaps) if gaps else 0, 4),
            "min_gap": round(min(gaps) if gaps else 0, 4),
            "capabilities": results,
        }


# ─── Value Function 3: PortfolioValueSimulation ────────────────────

def simulate_portfolio(scenario="baseline", params=None):
    params = params or {}
    q_projects = (
        "MATCH (p:Project) WHERE p.status = 'active' OR p.status = 'approved' "
        "OPTIONAL MATCH (p)-[r:CONTRIBUTES_TO]->(so:StrategicObjective) "
        "WITH p, collect({oid: so.id, weight: r.weight, confidence: r.confidence}) AS links "
        "RETURN p.id AS id, p.name AS name, p.budget AS budget, p.spent AS spent, "
        "p.status AS status, links"
    )
    projects = run_query(q_projects)
    if not projects:
        return {"scenario": scenario, "total_projects": 0, "portfolio_value": 0}

    total_budget = sum(p["budget"] or 0 for p in projects)
    total_spent = sum(p["spent"] or 0 for p in projects)

    adjustments = params.get("adjustments", {})
    terminate_ids = set(adjustments.get("terminate", []))
    reprioritize_map = adjustments.get("reprioritize", {})

    sim_projects = []
    for p in projects:
        if p["id"] in terminate_ids:
            continue
        rank_boost = reprioritize_map.get(p["id"], 0)
        link_value = sum(
            (l["weight"] or 0) * (l["confidence"] or 0) for l in p["links"] if l["oid"]
        )
        value = link_value * (1 + rank_boost)
        sim_projects.append({
            "id": p["id"], "name": p["name"],
            "budget": p["budget"] or 0, "spent": p["spent"] or 0,
            "link_value": round(link_value, 4),
            "adjusted_value": round(value, 4),
        })

    portfolio_value = sum(sp["adjusted_value"] for sp in sim_projects)
    active_budget = sum(sp["budget"] for sp in sim_projects)

    return {
        "scenario": scenario,
        "total_projects": len(projects),
        "active_projects": len(sim_projects),
        "terminated": len(terminate_ids),
        "total_budget": total_budget,
        "active_budget": active_budget,
        "total_spent": total_spent,
        "portfolio_value": round(portfolio_value, 4),
        "roi_estimate": round(
            portfolio_value / max(active_budget, 1), 4
        ),
        "projects": sim_projects,
    }


# ─── Value Function 4: ValueRealizationTracker ─────────────────────

def track_value_realization(outcome_id=None):
    if outcome_id:
        q = (
            "MATCH (vo:ValueOutcome {id: $oid}) "
            "RETURN vo.id AS id, vo.name AS name, "
            "vo.expected_value AS expected, vo.actual_value AS actual, "
            "vo.realization_pct AS realization, vo.status AS status"
        )
        result = run_query(q, {"oid": outcome_id})
        if not result:
            return None
        r = result[0]
        exp = r["expected"] or 0
        act = r["actual"] or 0
        return {
            "outcome_id": r["id"], "name": r["name"],
            "expected": exp, "actual": act,
            "realization_pct": round(act / max(exp, 0.001) * 100, 2),
            "prediction_error": round(abs(exp - act), 4),
            "status": r["status"],
        }
    else:
        q = (
            "MATCH (vo:ValueOutcome) "
            "RETURN vo.id AS id, vo.name AS name, "
            "vo.expected_value AS expected, vo.actual_value AS actual, "
            "vo.realization_pct AS realization, vo.status AS status"
        )
        results = run_query(q)
        tracked = []
        for r in results:
            exp = r["expected"] or 0
            act = r["actual"] or 0
            tracked.append({
                "outcome_id": r["id"], "name": r["name"],
                "expected": exp, "actual": act,
                "realization_pct": round(act / max(exp, 0.001) * 100, 2),
                "prediction_error": round(abs(exp - act), 4),
                "status": r["status"],
            })
        avg_real = sum(t["realization_pct"] for t in tracked) / max(len(tracked), 1)
        return {
            "total_outcomes": len(tracked),
            "avg_realization_pct": round(avg_real, 2),
            "outcomes": tracked,
        }
