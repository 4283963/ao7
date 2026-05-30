from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseParser(ABC):
    @abstractmethod
    def parse(self, raw_data: Any) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def source_name(self) -> str:
        pass

    def normalize(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized = []
        for r in records:
            normalized.append({
                "source": self.source_name(),
                "query_text": r.get("query_text", ""),
                "execution_time_ms": float(r.get("execution_time_ms", 0)),
                "timestamp": r.get("timestamp", ""),
                "host": r.get("host", ""),
                "database": r.get("database", ""),
                "extra_json": r.get("extra_json", "{}"),
            })
        return normalized
