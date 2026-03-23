"""Fetch server status from a URL and check UP/DOWN for configured servers."""
import logging
import re
from html import unescape
from typing import List, Tuple

import requests

from app.config import config

logger = logging.getLogger(__name__)


def _get_config() -> dict:
    return config.get("server_status", {})


def check_server_status() -> Tuple[bool, str, List[dict]]:
    """
    Fetch the status URL and determine UP/DOWN for each configured server.
    Returns (success, message, servers) where servers is [{ "server": str, "status": "UP"|"DOWN"|"UNKNOWN" }].
    success is True only if all servers are UP.
    """
    cfg = _get_config()
    url = (cfg.get("url") or "").strip()
    server_list = cfg.get("servers") or []
    server_list = [s.strip().rstrip(",") for s in server_list if s and str(s).strip()]

    if not url:
        return False, "Server status URL not configured (server_status.url in config).", []
    if not server_list:
        return False, "No servers configured (server_status.servers in config).", []

    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        text = resp.text
    except Exception as e:
        logger.exception("Failed to fetch server status URL")
        return False, "Could not fetch status page: " + str(e), []

    results = []
    content_type = (resp.headers.get("Content-Type") or "").lower()

    if "json" in content_type:
        try:
            data = resp.json()
            results = _parse_json_status(data, server_list)
        except Exception as e:
            logger.warning("JSON parse failed, falling back to text: %s", e)
            results = _parse_text_status(text, server_list)
    elif "html" in content_type or _looks_like_html(text):
        results = _parse_html_status(text, server_list)
        # If HTML parse left unknowns, try line-based fallback on visible text
        if any(r["status"] == "UNKNOWN" for r in results):
            fallback = _parse_text_status(text, server_list)
            for i, r in enumerate(results):
                if r["status"] == "UNKNOWN" and fallback[i]["status"] != "UNKNOWN":
                    r["status"] = fallback[i]["status"]
    else:
        results = _parse_text_status(text, server_list)

    down = [r["server"] for r in results if r["status"] == "DOWN"]
    unknown = [r["server"] for r in results if r["status"] == "UNKNOWN"]

    if down:
        return (
            False,
            "The following servers are DOWN: " + ", ".join(down),
            results,
        )
    if unknown:
        return (
            False,
            "Could not determine status for: " + ", ".join(unknown),
            results,
        )

    return True, "All of the servers listed below are UP.", results


def _looks_like_html(text: str) -> bool:
    if not text or not text.strip():
        return False
    s = text.lstrip()[:800].lower()
    return "<html" in s or "<!doctype html" in s or "<table" in s or "<tr" in s


def _parse_html_status(html: str, server_list: List[str]) -> List[dict]:
    """
    Parse dashboard HTML (table rows with user@host and UP/DOWN).
    Each <tr> is inspected; if it contains a configured server id, status is read from that row.
    """
    status_by: dict = {s: "UNKNOWN" for s in server_list}
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.IGNORECASE | re.DOTALL)
    for row_html in rows:
        row_text = unescape(re.sub(r"<[^>]+>", " ", row_html))
        row_text = re.sub(r"\s+", " ", row_text).strip()
        row_upper = row_text.upper()
        has_status = bool(re.search(r"\b(UP|DOWN)\b", row_upper))
        if not has_status:
            continue
        for server in server_list:
            if server not in row_text:
                continue
            if re.search(r"\bDOWN\b", row_upper):
                status_by[server] = "DOWN"
            elif re.search(r"\bUP\b", row_upper):
                status_by[server] = "UP"
    return [{"server": s, "status": status_by[s]} for s in server_list]


def _parse_json_status(data: dict, server_list: List[str]) -> List[dict]:
    """Try common JSON shapes: { servers: [ { name/id, status } ] } or list of objects."""
    results = []
    raw_list = data if isinstance(data, list) else data.get("servers") or data.get("data") or []
    status_by_name = {}
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        name = item.get("name") or item.get("id") or item.get("server") or item.get("host") or ""
        name = str(name).strip()
        st = (item.get("status") or item.get("state") or "").upper()
        if "UP" in st or st == "OK":
            status_by_name[name] = "UP"
        elif "DOWN" in st or st == "FAIL":
            status_by_name[name] = "DOWN"
        else:
            status_by_name[name] = "UNKNOWN"
    for s in server_list:
        results.append({"server": s, "status": status_by_name.get(s, "UNKNOWN")})
    return results


def _parse_text_status(text: str, server_list: List[str]) -> List[dict]:
    """Find each server in the text and look for UP/DOWN on the same line (or nearby)."""
    lines = text.replace("\r", "\n").split("\n")
    results = []
    for server in server_list:
        status = "UNKNOWN"
        for i, line in enumerate(lines):
            if server not in line:
                continue
            line_upper = line.upper()
            if re.search(r"\bUP\b", line_upper):
                status = "UP"
                break
            if re.search(r"\bDOWN\b", line_upper):
                status = "DOWN"
                break
            for j in range(max(0, i - 2), min(len(lines), i + 3)):
                l2 = lines[j].upper()
                if re.search(r"\bUP\b", l2):
                    status = "UP"
                    break
                if re.search(r"\bDOWN\b", l2):
                    status = "DOWN"
                    break
            if status != "UNKNOWN":
                break
        results.append({"server": server, "status": status})
    return results
