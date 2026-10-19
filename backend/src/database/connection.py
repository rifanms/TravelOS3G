import sqlite3
from pathlib import Path
from typing import Optional
from contextlib import contextmanager

class DatabaseConnection:
    """Manages SQLite database connections."""

    def __init__(self, db_path: str = "data/travelos.db"):
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection: Optional[sqlite3.Connection] = None

    def connect(self) -> sqlite3.Connection:
        """Create and return database connection."""
        if self._connection is None:
            self._connection = sqlite3.connect(str(self.db_path))
            self._connection.row_factory = sqlite3.Row
        return self._connection

    def close(self):
        """Close database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None

    @contextmanager
    def transaction(self):
        """Context manager for database transactions with auto-commit/rollback."""
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e

    def execute_script(self, script_path: str):
        """Execute SQL script file.

        Args:
            script_path: Path to .sql file
        """
        with open(script_path, 'r', encoding='utf-8') as f:
            script = f.read()

        with self.transaction() as conn:
            conn.executescript(script)

    def initialize_schema(self):
        """Initialize database schema from schema.sql."""
        schema_path = Path(__file__).parent / "schema.sql"
        if schema_path.exists():
            self.execute_script(str(schema_path))