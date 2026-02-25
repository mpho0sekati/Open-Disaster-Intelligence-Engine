# Create a DatabaseManager class that:
# 1. Takes db_path in __init__ and creates sqlite3 connection
# 2. Has init_schema() method that creates events table with this schema:
#    CREATE TABLE IF NOT EXISTS events (
#        id TEXT PRIMARY KEY,
#        source TEXT NOT NULL,
#        event_type TEXT NOT NULL,
#        magnitude REAL,
#        latitude REAL NOT NULL,
#        longitude REAL NOT NULL,
#        depth REAL,
#        timestamp DATETIME NOT NULL,
#        severity TEXT,
#        raw_json TEXT
#    )
# 3. Creates indexes on: timestamp, event_type, latitude, longitude
# 4. Has insert_event(event: dict) method that inserts or ignores on conflict
# 5. Has get_events(limit: int = 100, event_type: str = None) method
# 6. Implements context manager (__enter__ and __exit__)
# 7. Has close() method
# 8. Import logging and get logger
# 9. Ensure parent directory exists before creating database
import sqlite3
import json
from pathlib import Path
from typing import Dict, List, Optional
import logging

from odie.utils.logger import get_logger

logger = get_logger(__name__)


class DatabaseManager:
    """Manages SQLite database operations for disaster events."""

    def __init__(self, db_path: str):
        """Initialize database connection."""
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        logger.info(f"Database connection established: {db_path}")

    def init_schema(self) -> None:
        """Create database schema if it doesn't exist."""
        cursor = self.conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                event_type TEXT NOT NULL,
                magnitude REAL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                depth REAL,
                timestamp DATETIME NOT NULL,
                severity TEXT,
                raw_json TEXT
            )
            """
        )

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON events(timestamp)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_event_type ON events(event_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_latitude ON events(latitude)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_longitude ON events(longitude)")

        self.conn.commit()
        logger.info("Database schema initialized")

    def insert_event(self, event: Dict) -> bool:
        """Insert an event into the database."""
        cursor = self.conn.cursor()
        try:
            cursor.execute(
                """
                INSERT OR IGNORE INTO events 
                (id, source, event_type, magnitude, latitude, longitude, 
                 depth, timestamp, severity, raw_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["id"],
                    event["source"],
                    event["event_type"],
                    event.get("magnitude"),
                    event["latitude"],
                    event["longitude"],
                    event.get("depth"),
                    event["timestamp"],
                    event.get("severity"),
                    json.dumps(event.get("raw_json")) if event.get("raw_json") is not None else None,
                ),
            )
            self.conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"Error inserting event {event.get('id')}: {e}")
            return False

    def get_events(self, limit: int = 100, event_type: Optional[str] = None) -> List[Dict]:
        """Retrieve events from database."""
        cursor = self.conn.cursor()

        query = "SELECT * FROM events"
        params: List = []

        if event_type:
            query += " WHERE event_type = ?"
            params.append(event_type)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        self.close()


if __name__ == "__main__":
    db = DatabaseManager("data/test.db")
    db.init_schema()

    test_event = {
        "id": "test001",
        "source": "TEST",
        "event_type": "earthquake",
        "magnitude": 5.5,
        "latitude": 34.05,
        "longitude": -118.25,
        "timestamp": "2024-01-01T00:00:00Z",
        "severity": "medium",
    }
    db.insert_event(test_event)

    events = db.get_events(limit=5)
    print(f"Retrieved {len(events)} events")
    print(events[0] if events else "No events")

    db.close()