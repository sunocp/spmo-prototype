#!/usr/bin/env python
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from app.models.graph import run_query

app = create_app()


@app.cli.command("init-schema")
def init_schema():
    schema_path = os.path.join(os.path.dirname(__file__), "seed", "schema.cypher")
    with open(schema_path, "r", encoding="utf-8") as f:
        content = f.read()
    statements = [
        s.strip()
        for s in content.split(";")
        if s.strip() and not s.strip().startswith("//")
    ]
    for stmt in statements:
        try:
            run_query(stmt)
            print(f"OK: {stmt[:80]}...")
        except Exception as e:
            print(f"ERR: {stmt[:60]}... -> {e}")
    print("Schema initialization complete.")


@app.cli.command("seed-demo")
def seed_demo():
    from app.api.simulation import init_scenario

    result = init_scenario("enterprise")
    print(f"Seeded enterprise scenario: {result}")

    from app.models.repository import create_object, create_link

    r1 = create_object("Resource", {"name": "Senior Engineers", "type": "human", "quantity": 15, "availability": 0.8})
    r2 = create_object("Resource", {"name": "Cloud Budget", "type": "financial", "quantity": 500000, "availability": 0.9})
    r3 = create_object("Resource", {"name": "Data Scientists", "type": "human", "quantity": 5, "availability": 0.6})

    projects = list_objects("Project", limit=10)
    for proj in projects[:3]:
        create_link("REQUIRES", "Project", proj["id"], "Resource", r1, {"quantity": 3, "criticality": "high"})
        create_link("REQUIRES", "Project", proj["id"], "Resource", r2, {"quantity": 100000, "criticality": "medium"})

    risks = [
        {"name": "Key Talent Attrition", "probability": 0.3, "impact": 0.8, "severity": 0.7, "mitigation_status": "monitoring"},
        {"name": "Technology Disruption", "probability": 0.2, "impact": 0.9, "severity": 0.6, "mitigation_status": "none"},
        {"name": "Budget Overrun", "probability": 0.4, "impact": 0.6, "severity": 0.5, "mitigation_status": "mitigated"},
    ]
    objectives = list_objects("StrategicObjective", limit=10)
    for risk_data in risks:
        rid = create_object("StrategicRisk", risk_data)
        if objectives:
            import random
            obj = random.choice(objectives)
            create_link("AFFECTS", "StrategicRisk", rid, "StrategicObjective", obj["id"], {"impact_magnitude": risk_data["severity"]})

    print(f"Added resources, risks, and extra links")


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
