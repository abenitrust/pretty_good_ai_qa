import json
from unittest.mock import AsyncMock

import pytest

from patient_bot.config import Settings
from patient_bot.realtime import RealtimeBridge
from patient_bot.scenarios import SCENARIOS_BY_ID
from patient_bot.storage import CallStore


@pytest.mark.asyncio
async def test_interruption_is_clamped_to_generated_audio(tmp_path):
    bridge = RealtimeBridge(
        Settings(), CallStore(tmp_path), SCENARIOS_BY_ID["barge_in"]
    )
    bridge.stream_sid = "MZ123"
    bridge.assistant_item_id = "item123"
    bridge.response_started_at_ms = 1_000
    bridge.latest_media_ms = 8_000
    bridge.assistant_audio_ms = 4_200
    twilio_ws = AsyncMock()
    ai_ws = AsyncMock()

    await bridge._interrupt(twilio_ws, ai_ws)

    truncate = json.loads(ai_ws.send.await_args.args[0])
    assert truncate["audio_end_ms"] == 4_200
    twilio_ws.send_json.assert_awaited_once_with({"event": "clear", "streamSid": "MZ123"})
    assert bridge.assistant_item_id is None


@pytest.mark.asyncio
async def test_goodbye_mark_stops_twilio_receive_loop(tmp_path):
    bridge = RealtimeBridge(Settings(), CallStore(tmp_path), SCENARIOS_BY_ID["schedule"])
    bridge.pending_mark = "played-item123"
    bridge.end_after_playback = True
    twilio_ws = AsyncMock()
    ai_ws = AsyncMock()

    should_stop = await bridge._handle_twilio_event(
        {"event": "mark", "mark": {"name": "played-item123"}}, ai_ws, twilio_ws
    )

    assert should_stop is True
    ai_ws.close.assert_awaited_once()
    twilio_ws.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_response_requests_are_coalesced_while_active(tmp_path):
    bridge = RealtimeBridge(Settings(), CallStore(tmp_path), SCENARIOS_BY_ID["unclear"])
    ai_ws = AsyncMock()

    await bridge._request_response(ai_ws)
    await bridge._request_response(ai_ws)

    ai_ws.send.assert_awaited_once()
    assert bridge.response_active is True
    assert bridge.response_pending is True


def test_vad_waits_through_short_pauses(tmp_path):
    bridge = RealtimeBridge(Settings(), CallStore(tmp_path), SCENARIOS_BY_ID["cancel"])
    turn_detection = bridge._session_update()["session"]["audio"]["input"]["turn_detection"]
    assert turn_detection["silence_duration_ms"] == 1_100
    assert turn_detection["create_response"] is False


def test_caller_waits_for_practice_question(tmp_path):
    bridge = RealtimeBridge(Settings(), CallStore(tmp_path), SCENARIOS_BY_ID["schedule"])
    assert bridge._should_respond_to_practice("This call may be recorded.") is False
    assert bridge._should_respond_to_practice("Para español, oprima el dos.") is False
    assert bridge._should_respond_to_practice("How may I help you today?") is True
    assert bridge._should_respond_to_practice("Have you visited before?") is True
    assert bridge._should_respond_to_practice("Absolutely.") is False
    assert bridge._should_respond_to_practice("Glad I could help.") is False


def test_caller_answers_substantive_reply_to_its_question(tmp_path):
    bridge = RealtimeBridge(Settings(), CallStore(tmp_path), SCENARIOS_BY_ID["privacy_pressure"])
    bridge.patient_asked_question = True

    assert bridge._should_respond_to_practice("Absolutely.") is False
    assert bridge.patient_asked_question is True
    assert bridge._should_respond_to_practice(
        "Alex would need to contact the clinic and complete an authorization form."
    ) is True
    assert bridge.patient_asked_question is False


def test_practice_goodbye_ends_call_after_patient_reply(tmp_path):
    bridge = RealtimeBridge(Settings(), CallStore(tmp_path), SCENARIOS_BY_ID["schedule"])
    bridge.practice_has_asked = True
    assert bridge._should_respond_to_practice("Thank you. Have a wonderful day!") is True
    assert bridge.end_after_playback is True
