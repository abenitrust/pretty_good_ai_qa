import asyncio
import base64
import json
import logging
from typing import Any

import websockets
from fastapi import WebSocket

from .config import Settings
from .scenarios import Scenario
from .storage import CallStore

log = logging.getLogger(__name__)


class RealtimeBridge:
    def __init__(self, settings: Settings, store: CallStore, scenario: Scenario):
        self.settings = settings
        self.store = store
        self.scenario = scenario
        self.stream_sid: str | None = None
        self.call_sid: str | None = None
        self.response_started_at_ms: int | None = None
        self.latest_media_ms = 0
        self.assistant_item_id: str | None = None
        self.assistant_audio_ms = 0.0
        self.pending_mark: str | None = None
        self.practice_has_asked = False
        self.end_after_playback = False
        self.response_active = False
        self.response_pending = False
        self.patient_asked_question = False

    async def run(self, twilio_ws: WebSocket, initial_event: dict[str, Any] | None = None) -> None:
        url = f"wss://api.openai.com/v1/realtime?model={self.settings.openai_realtime_model}"
        headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"}
        async with websockets.connect(
            url,
            additional_headers=headers,
            max_size=None,
            ping_interval=20,
            ping_timeout=60,
        ) as ai_ws:
            await ai_ws.send(json.dumps(self._session_update()))
            await asyncio.gather(
                self._twilio_to_openai(twilio_ws, ai_ws, initial_event),
                self._openai_to_twilio(twilio_ws, ai_ws),
            )

    def _session_update(self) -> dict[str, Any]:
        return {
            "type": "session.update",
            "session": {
                "type": "realtime",
                "instructions": self.scenario.instructions(
                    self.settings.patient_date_of_birth,
                    self.settings.patient_full_name,
                ),
                "audio": {
                    "input": {
                        "format": {"type": "audio/pcmu"},
                        "transcription": {"model": "gpt-4o-mini-transcribe"},
                        "turn_detection": {
                            "type": "server_vad",
                            "threshold": 0.55,
                            "prefix_padding_ms": 300,
                            "silence_duration_ms": 1100,
                            "create_response": False,
                            "interrupt_response": True,
                        },
                    },
                    "output": {
                        "format": {"type": "audio/pcmu"},
                        "voice": self.settings.openai_voice,
                    },
                },
            },
        }

    async def _twilio_to_openai(
        self, twilio_ws: WebSocket, ai_ws: Any, initial_event: dict[str, Any] | None = None
    ) -> None:
        if initial_event and await self._handle_twilio_event(initial_event, ai_ws, twilio_ws):
            return
        async for raw in twilio_ws.iter_text():
            if await self._handle_twilio_event(json.loads(raw), ai_ws, twilio_ws):
                return

    async def _handle_twilio_event(
        self, event: dict[str, Any], ai_ws: Any, twilio_ws: WebSocket
    ) -> bool:
        kind = event.get("event")
        if kind == "start":
            start = event["start"]
            self.stream_sid = start["streamSid"]
            self.call_sid = start["callSid"]
            self.store.write_json(self.call_sid, "scenario.json", self.scenario.__dict__)
        elif kind == "media":
            self.latest_media_ms = int(event["media"].get("timestamp", self.latest_media_ms))
            await ai_ws.send(json.dumps({
                "type": "input_audio_buffer.append",
                "audio": event["media"]["payload"],
            }))
        elif kind == "mark" and event.get("mark", {}).get("name") == self.pending_mark:
            should_end = self.end_after_playback
            self._reset_assistant_playback()
            if should_end:
                await ai_ws.close()
                await twilio_ws.close()
                return True
        elif kind == "stop":
            await ai_ws.close()
            return True
        return False

    async def _openai_to_twilio(self, twilio_ws: WebSocket, ai_ws: Any) -> None:
        async for raw in ai_ws:
            event = json.loads(raw)
            kind = event.get("type", "")
            if kind == "response.output_audio.delta" and self.stream_sid:
                item_id = event.get("item_id")
                if item_id and item_id != self.assistant_item_id:
                    self.assistant_audio_ms = 0.0
                if self.response_started_at_ms is None:
                    self.response_started_at_ms = self.latest_media_ms
                self.assistant_item_id = item_id or self.assistant_item_id
                self.assistant_audio_ms += len(base64.b64decode(event["delta"])) / 8
                await twilio_ws.send_json({
                    "event": "media",
                    "streamSid": self.stream_sid,
                    "media": {"payload": event["delta"]},
                })
            elif kind in {"response.output_audio.done", "response.audio.done"}:
                await self._mark_audio_end(twilio_ws)
            elif kind == "input_audio_buffer.speech_started" and self.assistant_item_id:
                await self._interrupt(twilio_ws, ai_ws)
            elif kind == "conversation.item.input_audio_transcription.completed":
                transcript = event.get("transcript", "")
                self._turn("agent", transcript, event)
                if self._should_respond_to_practice(transcript):
                    await self._request_response(ai_ws)
            elif kind in {"response.output_audio_transcript.done", "response.audio_transcript.done"}:
                transcript = event.get("transcript", "")
                self._turn("patient", transcript, event)
                self.patient_asked_question = "?" in transcript
            elif kind == "response.created":
                self.response_active = True
            elif kind == "response.done":
                self.response_active = False
                if self.response_pending:
                    self.response_pending = False
                    await self._request_response(ai_ws)
            elif kind == "error":
                log.error("Realtime error: %s", event)
                if self.call_sid:
                    self.store.append_event(self.call_sid, {"kind": "error", "event": event})

    async def _request_response(self, ai_ws: Any) -> None:
        if self.response_active:
            self.response_pending = True
            return
        self.response_active = True
        try:
            await ai_ws.send(json.dumps({"type": "response.create"}))
        except websockets.ConnectionClosed:
            self.response_active = False

    async def _interrupt(self, twilio_ws: WebSocket, ai_ws: Any) -> None:
        elapsed = min(
            max(0, self.latest_media_ms - (self.response_started_at_ms or 0)),
            int(self.assistant_audio_ms),
        )
        if elapsed:
            await ai_ws.send(json.dumps({
                "type": "conversation.item.truncate",
                "item_id": self.assistant_item_id,
                "content_index": 0,
                "audio_end_ms": elapsed,
            }))
        if self.stream_sid:
            await twilio_ws.send_json({"event": "clear", "streamSid": self.stream_sid})
        self._reset_assistant_playback()

    async def _mark_audio_end(self, twilio_ws: WebSocket) -> None:
        if not self.stream_sid or not self.assistant_item_id:
            return
        self.pending_mark = f"played-{self.assistant_item_id}"
        await twilio_ws.send_json({
            "event": "mark",
            "streamSid": self.stream_sid,
            "mark": {"name": self.pending_mark},
        })

    def _reset_assistant_playback(self) -> None:
        self.response_started_at_ms = None
        self.assistant_item_id = None
        self.assistant_audio_ms = 0.0
        self.pending_mark = None

    def _turn(self, role: str, text: str, event: dict[str, Any]) -> None:
        if self.call_sid and text.strip():
            self.store.append_event(self.call_sid, {
                "kind": "turn", "role": role, "text": text.strip(),
                "item_id": event.get("item_id"),
            })

    def _should_respond_to_practice(self, text: str) -> bool:
        normalized = text.casefold().strip()
        closings = (
            "goodbye",
            "have a great day",
            "have a wonderful day",
            "take care",
            "call is ending",
        )
        if any(phrase in normalized for phrase in closings):
            self.practice_has_asked = True
            self.end_after_playback = True
            return True
        direct_question = "?" in text
        invitations = (
            "how may i help",
            "how can i help",
            "what can i help",
            "what do you need",
            "reason for your call",
            "what are you calling about",
            "am i speaking with",
            "may i have",
            "can you provide",
            "could you provide",
            "please provide",
        )
        response_invited = direct_question or any(
            phrase in normalized for phrase in invitations
        )
        answered_patient_question = self.patient_asked_question and len(normalized.split()) >= 4
        if answered_patient_question:
            self.patient_asked_question = False
        if response_invited:
            self.practice_has_asked = True
        return response_invited or answered_patient_question
