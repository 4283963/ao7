from parsers.base import BaseParser
from typing import List, Dict, Any
from datetime import datetime


class RedisParser(BaseParser):
    def source_name(self) -> str:
        return "redis"

    def parse(self, raw_data: Any) -> List[Dict[str, Any]]:
        if isinstance(raw_data, list):
            return self._parse_slowlog_entries(raw_data)
        if isinstance(raw_data, str):
            return self._parse_log_text(raw_data)
        return []

    def _parse_slowlog_entries(self, entries: List[List]) -> List[Dict[str, Any]]:
        records = []
        for entry in entries:
            if len(entry) < 4:
                continue
            record = {
                "query_text": self._extract_command(entry),
                "execution_time_ms": entry[2] / 1000.0 if isinstance(entry[2], (int, float)) else 0.0,
                "timestamp": datetime.utcfromtimestamp(entry[1]).isoformat() if isinstance(entry[1], (int, float)) else "",
                "host": "redis",
                "database": str(entry[0]) if len(entry) > 0 else "0",
                "extra_json": str({
                    "client": entry[3] if len(entry) > 3 else "",
                    "client_name": entry[4] if len(entry) > 4 else "",
                }),
            }
            records.append(record)
        return self.normalize(records)

    def _parse_log_text(self, text: str) -> List[Dict[str, Any]]:
        records = []
        for line in text.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) < 3:
                continue
            record = {
                "query_text": " ".join(parts[2:]),
                "execution_time_ms": float(parts[1]) if parts[1].replace(".", "", 1).isdigit() else 0.0,
                "timestamp": parts[0],
                "host": "redis",
                "database": "0",
                "extra_json": "{}",
            }
            records.append(record)
        return self.normalize(records)

    def _extract_command(self, entry: List) -> str:
        if len(entry) >= 5 and isinstance(entry[4], list):
            return " ".join(str(c) for c in entry[4])
        if len(entry) >= 5 and isinstance(entry[4], str):
            return entry[4]
        return ""
