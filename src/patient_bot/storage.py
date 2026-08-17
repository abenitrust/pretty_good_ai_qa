import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class CallStore:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def directory(self, call_sid: str) -> Path:
        path = self.root / call_sid
        path.mkdir(parents=True, exist_ok=True)
        return path

    def write_json(self, call_sid: str, name: str, data: Any) -> None:
        path = self.directory(call_sid) / name
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

    def append_event(self, call_sid: str, event: dict[str, Any]) -> None:
        event = {"recorded_at": datetime.now(UTC).isoformat(), **event}
        with (self.directory(call_sid) / "events.jsonl").open("a") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")

    def transcript(self, call_sid: str) -> list[dict[str, str]]:
        path = self.directory(call_sid) / "events.jsonl"
        if not path.exists():
            return []
        turns = []
        for line in path.read_text().splitlines():
            event = json.loads(line)
            if event.get("kind") == "turn" and event.get("text"):
                turns.append({"role": event["role"], "text": event["text"]})
        return turns

    def write_transcript(self, call_sid: str) -> Path:
        turns = self.transcript(call_sid)
        text = "\n\n".join(f"{t['role'].upper()}: {t['text']}" for t in turns) + "\n"
        path = self.directory(call_sid) / "transcript.txt"
        path.write_text(text)
        return path
