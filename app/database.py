"""Oracle DB connection and query execution for data loading."""
import logging
from contextlib import contextmanager
from typing import Any, Generator, List, Optional, Tuple

import oracledb

from app.config import config

logger = logging.getLogger(__name__)


def get_connection_params() -> dict:
    """Build connection params for oracledb thin mode. Never use a single
    connection_string as dsn to avoid DPY-4027 (config directory lookup)."""
    db = config.get("database", {})
    host = db.get("host")
    port = db.get("port")
    service = db.get("service_name")
    user = db.get("user") or ""
    password = db.get("password") or ""

    conn_str = db.get("connection_string")
    if conn_str and (not host or not user):
        # Parse "user/password@host:port/service_name" into components
        import re
        m = re.match(r"([^/]+)/([^@]*)@([^:]+):(\d+)/(.+)", conn_str.strip())
        if m:
            user, password, host, port, service = m.group(1), m.group(2), m.group(3), int(m.group(4)), m.group(5)

    host = host or "localhost"
    port = int(port or 1521)
    service = (service or "ORCL").strip()
    dsn = oracledb.makedsn(host, port, service_name=service)
    return {"user": user, "password": password, "dsn": dsn}


@contextmanager
def get_connection():
    """Yield an Oracle connection. Caller must not hold it for long."""
    params = get_connection_params()
    conn = oracledb.connect(**params)
    try:
        yield conn
    finally:
        conn.close()


def execute_query(
    sql: str,
    params: Optional[dict] = None,
) -> Tuple[List[str], List[Tuple[Any, ...]]]:
    """
    Execute a single query and return column names and rows.
    Returns (columns, rows).
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params or {})
            columns = [d[0] for d in cursor.description] if cursor.description else []
            rows = cursor.fetchall()
            return columns, rows
        finally:
            cursor.close()


def execute_queries(
    query_list: List[dict],
) -> List[dict]:
    """
    Execute multiple named queries. Each item in query_list should have
    'name' and 'sql'. Returns list of { name, columns, rows, row_count, error }.
    """
    results = []
    for item in query_list:
        name = item.get("name", "Unnamed")
        sql = item.get("sql", "").strip()
        if not sql:
            results.append({
                "name": name,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "error": "Empty SQL",
            })
            continue
        try:
            columns, rows = execute_query(sql)
            results.append({
                "name": name,
                "columns": columns,
                "rows": [tuple(r) for r in rows],
                "row_count": len(rows),
                "error": None,
            })
        except Exception as e:
            logger.exception("Query failed: %s", name)
            results.append({
                "name": name,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "error": str(e),
            })
    return results
