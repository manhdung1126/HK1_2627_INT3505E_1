import os
from flask import Flask, jsonify
from sqlalchemy import create_engine
from sqlalchemy.orm import scoped_session, sessionmaker

from analytics import Base, install_analytics


def create_app(db_url=None):
    app = Flask(__name__)
    url = db_url or os.environ.get("DATABASE_URL", "sqlite:///analytics.db")
    engine = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    db = scoped_session(sessionmaker(bind=engine))

    install_analytics(app, db)

    @app.teardown_appcontext
    def _shutdown_session(exc=None):
        db.remove()

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/v1/pricing")
    def pricing():
        return jsonify({
            "v": "2026-08-31",
            "tiers": {"free": [10_000, 0.50], "pro": [1_000_000, 0.30], "ent": [None, 0.10]},
        })

    app.db_session = db
    app.db_engine = engine
    return app


if __name__ == "__main__":
    create_app().run(port=5000)
