import os
from neo4j import GraphDatabase


def _create_driver():
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD", "spmo2026password")
    return GraphDatabase.driver(uri, auth=(user, password))


_driver = None


def _get_driver():
    global _driver
    if _driver is None:
        _driver = _create_driver()
    return _driver


class Neo4jConnection:
    _driver = None
    _app = None

    def init_app(self, app):
        self._app = app
        global _driver
        _driver = GraphDatabase.driver(
            app.config["NEO4J_URI"],
            auth=(app.config["NEO4J_USER"], app.config["NEO4J_PASSWORD"]),
        )
        self._driver = _driver

    @classmethod
    def get_driver(cls):
        return _get_driver()

    @classmethod
    def close(cls):
        global _driver
        if _driver:
            _driver.close()
            _driver = None


def run_query(query, parameters=None):
    driver = _get_driver()
    with driver.session() as session:
        result = session.run(query, parameters or {})
        return [record.data() for record in result]


def run_write(query, parameters=None):
    driver = _get_driver()
    with driver.session() as session:
        result = session.run(query, parameters or {})
        return [record.data() for record in result]
