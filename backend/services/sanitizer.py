import re
import json
from typing import Dict, Any


def sanitize_query_text(source: str, text: str) -> str:
    if not text:
        return ""

    text = _escape_special_chars(text)

    if source == "mysql":
        return _sanitize_sql(text)
    elif source == "redis":
        return _sanitize_redis(text)
    elif source == "elasticsearch":
        return _sanitize_es(text)

    return text[:2000]


def _escape_special_chars(text: str) -> str:
    text = text.replace("\x00", "")
    text = text.replace("\r", " ")
    text = text.replace("\n", " ")
    text = text.replace("\t", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _sanitize_sql(sql: str) -> str:
    sql = sql.strip()

    sql = re.sub(r"IN\s*\([^)]+\)", "IN (?)", sql, flags=re.IGNORECASE)

    sql = re.sub(r"VALUES\s*\([^)]+\)", "VALUES (?)", sql, flags=re.IGNORECASE)

    sql = re.sub(r"(?i)([=<>!]+)\s*'[^']*'", r"\1 ?", sql)

    sql = re.sub(r"([=<>!]+)\s*\"[^\"]*\"", r"\1 ?", sql)

    sql = re.sub(r"([=<>!]+)\s*[\d.]+", r"\1 ?", sql)

    sql = re.sub(r"(?i)LIKE\s+'[^']*'", "LIKE ?", sql)

    sql = re.sub(r"(?i)BETWEEN\s+[\d.]+\s+AND\s+[\d.]+", "BETWEEN ? AND ?", sql)

    sql = re.sub(r"=\s*[a-f0-9\-]{32,64}", " = ?", sql, flags=re.IGNORECASE)

    sql = re.sub(r"['\"][^'\"]{100,}['\"]", "?", sql)

    sql = re.sub(r"\s+", " ", sql).strip()

    if len(sql) > 2000:
        sql = sql[:2000] + "..."

    return sql


def _sanitize_redis(cmd: str) -> str:
    parts = cmd.split()
    if not parts:
        return cmd

    cmd_name = parts[0].upper()
    key_part = parts[1] if len(parts) > 1 else ""

    result = [cmd_name]
    if key_part:
        result.append(key_part)

    if len(parts) > 2:
        result.append("[...]")

    sanitized = " ".join(result)

    if len(sanitized) > 500:
        sanitized = sanitized[:500] + "..."

    return sanitized


def _sanitize_es(query: str) -> str:
    try:
        obj = json.loads(query)
        obj = _sanitize_es_dict(obj)
        result = json.dumps(obj, ensure_ascii=False)
        if len(result) > 2000:
            result = result[:2000] + "..."
        return result
    except (json.JSONDecodeError, TypeError):
        if len(query) > 2000:
            return query[:2000] + "..."
        return query


def _sanitize_es_dict(obj: Any) -> Any:
    if isinstance(obj, dict):
        result = {}
        for k, v in obj.items():
            if k.lower() in ["query", "match", "term", "terms", "prefix", "wildcard", "regexp"]:
                if isinstance(v, (str, int, float)):
                    result[k] = "?"
                elif isinstance(v, dict):
                    inner = {}
                    for k2, v2 in v.items():
                        if isinstance(v2, (str, int, float)):
                            inner[k2] = "?"
                        else:
                            inner[k2] = _sanitize_es_dict(v2)
                    result[k] = inner
                else:
                    result[k] = _sanitize_es_dict(v)
            else:
                result[k] = _sanitize_es_dict(v)
        return result
    elif isinstance(obj, list):
        if len(obj) > 10:
            return ["[...]", "?", "?"]
        return [_sanitize_es_dict(item) for item in obj]
    elif isinstance(obj, str):
        if len(obj) > 50:
            return "?"
        return obj
    elif isinstance(obj, (int, float)):
        return "?"
    else:
        return obj
