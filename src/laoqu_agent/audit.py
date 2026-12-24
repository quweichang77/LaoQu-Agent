"""Tamper-evident decision audit log (hash-chained JSONL)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AuditEvent:
    seq: int
    timestamp: str
    event_type: str
    actor: str
    payload: dict[str, Any] = field(default_factory=dict)
    prev_hash: str = "0" * 64
    hash: str = ""

    def compute_hash(self) -> str:
        body = {
            "seq": self.seq,
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "actor": self.actor,
            "payload": self.payload,
            "prev_hash": self.prev_hash,
        }
        raw = json.dumps(body, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class AuditLog:
    """Append-only, hash-chained log of every governance decision."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else None
        self._events: list[AuditEvent] = []
        if self.path and self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._events.append(AuditEvent(**json.loads(line)))

    def append(self, event_type: str, actor: str, **payload: Any) -> AuditEvent:
        prev_hash = self._events[-1].hash if self._events else "0" * 64
        event = AuditEvent(
            seq=len(self._events),
            timestamp=datetime.now(timezone.utc).isoformat(),
            event_type=event_type,
            actor=actor,
            payload=payload,
            prev_hash=prev_hash,
        )
        event = AuditEvent(
            **{**asdict(event), "hash": event.compute_hash()}
        )
        self._events.append(event)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(asdict(event), ensure_ascii=False, default=str) + "\n")
        return event

    @property
    def events(self) -> list[AuditEvent]:
        return list(self._events)

    def verify(self) -> bool:
        prev = "0" * 64
        for idx, event in enumerate(self._events):
            if event.seq != idx or event.prev_hash != prev:
                return False
            if event.hash != event.compute_hash():
                return False
            prev = event.hash
        return True
