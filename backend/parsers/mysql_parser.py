from parsers.base import BaseParser
from typing import List, Dict, Any, Optional
import re
from datetime import datetime


class MysqlParser(BaseParser):
    def source_name(self) -> str:
        return "mysql"

    def parse(self, raw_data: Any) -> List[Dict[str, Any]]:
        if isinstance(raw_data, str):
            return self._parse_log_text(raw_data)
        if isinstance(raw_data, list):
            return raw_data
        return []

    def _parse_log_text(self, text: str) -> List[Dict[str, Any]]:
        records = []
        entries = re.split(r"(?=# Time: )", text)
        for entry in entries:
            if not entry.strip():
                continue
            record = self._parse_entry(entry)
            if record:
                records.append(record)
        return self.normalize(records)

    def _parse_entry(self, entry: str) -> Optional[Dict[str, Any]]:
        time_match = re.search(r"# Time: (.+)", entry)
        user_match = re.search(r"# User@Host: (.+)", entry)
        query_time_match = re.search(r"# Query_time: ([\d.]+)", entry)
        lock_time_match = re.search(r"Lock_time: ([\d.]+)", entry)
        rows_sent_match = re.search(r"Rows_sent: (\d+)", entry)
        rows_examined_match = re.search(r"Rows_examined: (\d+)", entry)
        db_match = re.search(r"use (\S+);", entry)

        sql_lines = []
        in_sql = False
        for line in entry.split("\n"):
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and not stripped.startswith("use ") and not stripped.startswith("SET "):
                in_sql = True
                sql_lines.append(stripped)
            elif in_sql and stripped.startswith("SET "):
                break

        if not sql_lines:
            return None

        timestamp_str = time_match.group(1).strip() if time_match else ""
        try:
            ts = datetime.strptime(timestamp_str, "%Y-%m-%dT%H:%M:%S.%fZ")
        except ValueError:
            try:
                ts = datetime.strptime(timestamp_str, "%y%m%d %H:%M:%S")
            except ValueError:
                ts = datetime.utcnow()

        return {
            "query_text": " ".join(sql_lines),
            "execution_time_ms": float(query_time_match.group(1)) * 1000 if query_time_match else 0.0,
            "timestamp": ts.isoformat(),
            "host": user_match.group(1).strip() if user_match else "",
            "database": db_match.group(1) if db_match else "",
            "extra_json": str({
                "lock_time_ms": float(lock_time_match.group(1)) * 1000 if lock_time_match else 0.0,
                "rows_sent": int(rows_sent_match.group(1)) if rows_sent_match else 0,
                "rows_examined": int(rows_examined_match.group(1)) if rows_examined_match else 0,
            }),
        }
