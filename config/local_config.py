"""Database connection settings supplied through environment variables."""

import os

config = {
    "host": os.environ.get("PROTEOME_DB_HOST", "localhost"),
    "port": int(os.environ.get("PROTEOME_DB_PORT", "5432")),
    "user": os.environ.get("PROTEOME_DB_USER", ""),
    "password": os.environ.get("PROTEOME_DB_PASSWORD", ""),
    "database": os.environ.get("PROTEOME_DB_NAME", ""),
}
