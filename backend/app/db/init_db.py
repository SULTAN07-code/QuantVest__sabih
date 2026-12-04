"""Explicit development schema bootstrap.

For production, replace create_all with reviewed Alembic migrations before deployment.
"""
from app.api.routes.core import Base, engine

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("QuantVest database schema initialized.")
