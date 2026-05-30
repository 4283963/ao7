from parsers.base import BaseParser
from typing import List, Dict, Any
from datetime import datetime
import json


class ElasticsearchParser(BaseParser):
    def source_name(self) -> str:
        return "elasticsearch"

    def parse(self, raw_data: Any) -> List[Dict[str, Any]]:
        if isinstance(raw_data, str):
            return self._parse_log_text(raw_data)
        if isinstance(raw_data, list):
            return self._parse_entries(raw_data)
        return []

    def _parse_entries(self, entries: List[Dict]) -> List[Dict[str, Any]]:
        records = []
        for entry in entries:
            record = {
                "query_text": self._extract_query(entry),
                "execution_time_ms": entry.get("took", entry.get("duration_ms", 0)),
                "timestamp": entry.get("timestamp", entry.get("@timestamp", "")),
                "host": entry.get("host", entry.get("source_node", {}).get("name", "elasticsearch")),
                "database": entry.get("indices", entry.get("index", "")),
                "extra_json": str({
                    "search_type": entry.get("search_type", ""),
                    "total_shards": entry.get("total_shards", 0),
                    "hits": entry.get("hits", {}).get("total", {}).get("value", 0) if isinstance(entry.get("hits"), dict) else 0,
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
            try:
                entry = json.loads(line)
                records.append(self._parse_json_entry(entry))
            except json.JSONDecodeError:
                continue
        return self.normalize(records)

    def _parse_json_entry(self, entry: Dict) -> Dict[str, Any]:
        return {
            "query_text": self._extract_query(entry),
            "execution_time_ms": entry.get("took", entry.get("duration_ms", 0)),
            "timestamp": entry.get("timestamp", entry.get("@timestamp", "")),
            "host": entry.get("host", ""),
            "database": entry.get("indices", entry.get("index", "")),
            "extra_json": str({
                "search_type": entry.get("search_type", ""),
                "total_shards": entry.get("total_shards", 0),
            }),
        }

    def _extract_query(self, entry: Dict) -> str:
        if "query" in entry:
            if isinstance(entry["query"], str):
                return entry["query"]
            return json.dumps(entry["query"], ensure_ascii=False)
        if "body" in entry and isinstance(entry["body"], dict):
            if "query" in entry["body"]:
                return json.dumps(entry["body"]["query"], ensure_ascii=False)
            return json.dumps(entry["body"], ensure_ascii=False)
        return ""
