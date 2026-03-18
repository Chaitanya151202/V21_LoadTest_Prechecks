"""VTS (Virtual Table Server) adapter: clear existing data and load new data."""
import csv
import logging
from pathlib import Path
from typing import Any, List, Optional, Tuple

import requests

from app.config import config, BASE_DIR

logger = logging.getLogger(__name__)


def _vts_cfg() -> dict:
    return config.get("vts", {})


def clear_vts() -> Tuple[bool, str]:
    """
    Clear current data in VTS.
    Returns (success, message).
    """
    vts = _vts_cfg()
    vts_type = vts.get("type", "none")

    if vts_type == "none":
        return True, "VTS type is 'none'; skip clear."

    if vts_type == "file":
        out_dir = BASE_DIR / vts.get("output_dir", "vts_data")
        out_dir.mkdir(parents=True, exist_ok=True)
        # Clear = delete existing CSV files in that folder (optional; we overwrite on load anyway)
        for f in out_dir.glob("*.csv"):
            try:
                f.unlink()
            except Exception as e:
                logger.warning("Could not remove %s: %s", f, e)
        return True, f"Cleared file output dir: {out_dir}"

    if vts_type == "api":
        base = (vts.get("base_url") or "").rstrip("/")
        endpoint = (vts.get("clear_endpoint") or "/api/clear").lstrip("/")
        table_name = vts.get("table_name") or "default"
        url = f"{base}/{endpoint}" if base else ""
        if not url:
            return False, "VTS API base_url not configured."
        try:
            r = requests.post(url, params={"table": table_name}, timeout=30)
            if not r.ok:
                r = requests.post(url, json={"table": table_name}, timeout=30)
            if not r.ok:
                r = requests.get(url, params={"table": table_name}, timeout=30)
            r.raise_for_status()
            return True, r.text or "VTS cleared."
        except Exception as e:
            logger.exception("VTS clear failed")
            return False, str(e)

    return False, f"Unknown VTS type: {vts_type}"


def load_to_vts(
    query_results: List[dict],
) -> Tuple[bool, str]:
    """
    Load query results into VTS.
    query_results: list of { name, columns, rows } from execute_queries.
    Returns (success, message).
    """
    vts = _vts_cfg()
    vts_type = vts.get("type", "none")

    if vts_type == "none":
        return True, "VTS type is 'none'; data not sent to VTS."

    if vts_type == "file":
        out_dir = BASE_DIR / vts.get("output_dir", "vts_data")
        out_dir.mkdir(parents=True, exist_ok=True)
        for i, qr in enumerate(query_results):
            name = qr.get("name", f"query_{i}").replace(" ", "_")
            columns = qr.get("columns", [])
            rows = qr.get("rows", [])
            path = out_dir / f"{name}.csv"
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if columns:
                    w.writerow(columns)
                w.writerows(rows)
            logger.info("Wrote %s rows to %s", len(rows), path)
        return True, f"Data written to {out_dir} (import these CSVs into VTS as needed)."

    if vts_type == "api":
        base = (vts.get("base_url") or "").rstrip("/")
        endpoint = (vts.get("load_endpoint") or "/api/load").lstrip("/")
        table_name = vts.get("table_name") or "default"
        url = f"{base}/{endpoint}" if base else ""
        if not url:
            return False, "VTS API base_url not configured."
        payload = {"table": table_name, "data": []}
        for qr in query_results:
            payload["data"].append({
                "columns": qr.get("columns", []),
                "rows": [[str(c) for c in row] for row in qr.get("rows", [])],
            })
        try:
            r = requests.post(url, json=payload, timeout=120)
            if r.status_code in (404, 405, 400):
                r2 = requests.post(url, json=payload["data"] if isinstance(payload.get("data"), list) else payload, timeout=120)
                if r2.ok:
                    r = r2
            r.raise_for_status()
            return True, r.text or "Data loaded to VTS."
        except Exception as e:
            logger.exception("VTS load failed")
            return False, str(e)

    return False, f"Unknown VTS type: {vts_type}"


def _transform_result_for_vts(qr: dict, query_config: dict) -> dict:
    """If query has vts_columns and split_column_by, split first column into multiple columns."""
    vts_cols = query_config.get("vts_columns")
    split_by = query_config.get("split_column_by")
    if not vts_cols or not split_by or not qr.get("rows"):
        return qr
    columns = list(vts_cols)
    new_rows = []
    for row in qr["rows"]:
        if not row:
            continue
        cell = str(row[0]) if row else ""
        parts = [p.strip() for p in cell.split(split_by, len(columns) - 1)]
        if len(parts) < len(columns):
            parts.extend([""] * (len(columns) - len(parts)))
        new_rows.append(tuple(parts[: len(columns)]))
    return {
        "name": qr.get("name"),
        "columns": columns,
        "rows": new_rows,
        "row_count": len(new_rows),
        "error": None,
    }


def run_data_loading(
    clear_first: bool = True,
) -> dict:
    """
    Full data loading flow: optionally clear VTS, run configured queries, load to VTS.
    Returns { success, clear_result, query_results, load_result, message }.
    """
    from app.database import execute_queries

    db = config.get("database", {})
    queries = db.get("queries", [])
    if not queries:
        return {
            "success": False,
            "clear_result": None,
            "query_results": [],
            "load_result": None,
            "message": "No queries configured in config.yaml (database.queries).",
        }
    clear_ok, clear_msg = True, "Skipped"
    if clear_first:
        clear_ok, clear_msg = clear_vts()
        if not clear_ok:
            return {
                "success": False,
                "clear_result": {"success": False, "message": clear_msg},
                "query_results": [],
                "load_result": None,
                "message": f"VTS clear failed: {clear_msg}",
            }
    query_results = execute_queries(queries)
    errors = [r for r in query_results if r.get("error")]
    if errors:
        return {
            "success": False,
            "clear_result": {"success": True, "message": clear_msg},
            "query_results": query_results,
            "load_result": None,
            "message": f"Query errors: {[e.get('error') for e in errors]}",
        }
    # Apply per-query VTS column mapping (e.g. split "ban,sub" -> P_BAN, P_SUBSCRIBER)
    transformed = []
    for i, qr in enumerate(query_results):
        qc = queries[i] if i < len(queries) else {}
        transformed.append(_transform_result_for_vts(qr, qc))
    load_ok, load_msg = load_to_vts(transformed)
    return {
        "success": load_ok,
        "clear_result": {"success": clear_ok, "message": clear_msg},
        "query_results": transformed,
        "load_result": {"success": load_ok, "message": load_msg},
        "message": load_msg if load_ok else f"Load failed: {load_msg}",
    }
