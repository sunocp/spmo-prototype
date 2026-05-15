import os


class Config:
    NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "spmo2026password")
    NEO4J_DATABASE = os.environ.get("NEO4J_DATABASE", "neo4j")
    SECRET_KEY = os.environ.get("SECRET_KEY", "spmo-prototype-secret-key-2026")
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
