import os
from flask import Flask
from .config import Config
from .models.graph import Neo4jConnection, run_query


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    neo4j_conn = Neo4jConnection()
    neo4j_conn.init_app(app)

    with app.app_context():
        try:
            schema_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "seed", "schema.cypher")
            if os.path.exists(schema_path):
                with open(schema_path, "r", encoding="utf-8") as f:
                    content = f.read()
                statements = [s.strip() for s in content.split(";") if s.strip() and not s.strip().startswith("//")]
                for stmt in statements:
                    try:
                        run_query(stmt)
                    except Exception:
                        pass
        except Exception:
            pass

    from .api.objects import objects_bp
    from .api.links import links_bp
    from .api.actions import actions_bp
    from .api.analytics import analytics_bp
    from .api.simulation import simulation_bp
    from .api.ai import ai_bp
    from .api.views import views_bp

    app.register_blueprint(objects_bp, url_prefix="/api/objects")
    app.register_blueprint(links_bp, url_prefix="/api/links")
    app.register_blueprint(actions_bp, url_prefix="/api/actions")
    app.register_blueprint(analytics_bp, url_prefix="/api/analytics")
    app.register_blueprint(simulation_bp, url_prefix="/api/simulation")
    app.register_blueprint(ai_bp, url_prefix="/api/ai")
    app.register_blueprint(views_bp)

    return app
