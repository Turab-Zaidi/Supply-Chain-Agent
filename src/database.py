import sqlite3
import json
from src.config import DB_PATH

def search_suppliers(name: str = None, component: str = None, country: str = None) -> str:
    """
    Search the internal supplier database using specific filters.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Build the query dynamically based on provided arguments
        query = "SELECT * FROM suppliers WHERE 1=1"
        params = []

        if name:
            query += " AND name LIKE ?"
            params.append(f"%{name}%")
        if component:
            query += " AND component LIKE ?"
            params.append(f"%{component}%")
        if country:
            query += " AND country LIKE ?"
            params.append(f"%{country}%")

        cursor.execute(query, params)
        rows = cursor.fetchall()
        results = [dict(row) for row in rows]

        if not results:
            return json.dumps({"error": "No suppliers found matching those criteria in our certified database."})

        return json.dumps(results)

    except sqlite3.Error as e:
        return json.dumps({"error": f"Database error: {str(e)}"})
    finally:
        if conn:
            conn.close()