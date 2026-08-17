import logging
import secrets
import time

import httpx
from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import Connect, VoiceResponse

from .config import Settings
from .realtime import RealtimeBridge
from .scenarios import SCENARIOS_BY_ID
from .storage import CallStore

logging.basicConfig(level=logging.INFO)
settings = Settings()
store = CallStore(settings.calls_dir)
app = FastAPI(title="Athena patient bot")
media_tickets: dict[str, tuple[str, float]] = {}


async def _valid_twilio_request(request: Request) -> bool:
    if not settings.verify_twilio_signatures:
        return True
    signature = request.headers.get("X-Twilio-Signature", "")
    form = dict(await request.form())
    # Behind a tunnel/reverse proxy Starlette sees the internal HTTP request, while
    # Twilio signs the public HTTPS callback URL configured on the call.
    public_url = settings.public_base_url + request.url.path
    if request.url.query:
        public_url += f"?{request.url.query}"
    return RequestValidator(settings.twilio_auth_token).validate(public_url, form, signature)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/twiml")
async def twiml(request: Request, scenario: str) -> Response:
    if not await _valid_twilio_request(request):
        return Response("invalid signature", status_code=403)
    if scenario not in SCENARIOS_BY_ID:
        return Response("unknown scenario", status_code=400)
    ws_origin = settings.public_base_url.replace("https://", "wss://").replace("http://", "ws://")
    ticket = secrets.token_urlsafe(32)
    media_tickets[ticket] = (scenario, time.monotonic() + 300)
    voice = VoiceResponse()
    connect = Connect()
    stream = connect.stream(url=f"{ws_origin}/media")
    stream.parameter(name="scenario", value=scenario)
    stream.parameter(name="ticket", value=ticket)
    voice.append(connect)
    return Response(str(voice), media_type="application/xml")


@app.websocket("/media")
async def media(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        initial_event = await websocket.receive_json()
        if initial_event.get("event") == "connected":
            initial_event = await websocket.receive_json()
    except WebSocketDisconnect:
        return
    if initial_event.get("event") != "start":
        await websocket.close(code=1008)
        return
    parameters = initial_event.get("start", {}).get("customParameters", {})
    scenario = parameters.get("scenario", "")
    ticket = parameters.get("ticket", "")
    selected = SCENARIOS_BY_ID.get(scenario)
    issued = media_tickets.pop(ticket, None)
    valid_ticket = issued and secrets.compare_digest(issued[0], scenario) and issued[1] > time.monotonic()
    if not selected or not valid_ticket:
        await websocket.close(code=1008)
        return
    try:
        await RealtimeBridge(settings, store, selected).run(websocket, initial_event)
    except WebSocketDisconnect:
        pass


@app.post("/callbacks/call")
async def call_callback(request: Request) -> Response:
    if not await _valid_twilio_request(request):
        return Response("invalid signature", status_code=403)
    form = dict(await request.form())
    call_sid = form.get("CallSid")
    if call_sid:
        store.write_json(call_sid, "call-status.json", form)
        if form.get("CallStatus") in {"completed", "busy", "failed", "no-answer", "canceled"}:
            store.write_transcript(call_sid)
    return Response(status_code=204)


@app.post("/callbacks/recording")
async def recording_callback(request: Request) -> Response:
    if not await _valid_twilio_request(request):
        return Response("invalid signature", status_code=403)
    form = dict(await request.form())
    call_sid = form.get("CallSid")
    if call_sid and form.get("RecordingStatus") == "completed":
        url = form["RecordingUrl"] + ".mp3"
        async with httpx.AsyncClient(auth=(settings.twilio_account_sid, settings.twilio_auth_token)) as client:
            result = await client.get(url)
            result.raise_for_status()
        (store.directory(call_sid) / "recording.mp3").write_bytes(result.content)
        store.write_json(call_sid, "recording.json", form)
    return Response(status_code=204)
