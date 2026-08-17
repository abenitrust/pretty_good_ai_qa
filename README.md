# Athena Patient Bot

A Python voice bot that calls **only** the Pretty Good AI assessment line, behaves like a
realistic patient, records both sides, saves live transcripts, and produces evidence-linked QA
findings. The destination is hard-coded and validated as `+18054398008`.

## What it does

- Seventeen varied scenarios, including the ten baseline workflows plus accent comprehension,
  frustrated interruption, correction handling, accessibility escalation, privacy pressure, and
  paired location-consistency reproduction controls.
- Low-latency, speech-to-speech calls via Twilio bidirectional Media Streams and OpenAI Realtime.
- Dual-channel MP3 recording plus speaker-labelled transcript and raw event log per call.
- Post-call structured analysis that avoids treating unsupported guesses as bugs.
- Guardrails: fixed destination, one originating number, maximum ten calls per run, three-minute
  call cap, dry-run default, and Twilio webhook validation.

## Prerequisites

- Python 3.11+
- A Twilio number capable of outbound US calls
- An OpenAI API key with Realtime API access
- A public HTTPS tunnel such as ngrok or Cloudflare Tunnel
- Consent/legal compliance for call recording in every relevant jurisdiction

Do not call the number displayed by the Athena signup flow. This project permits only the
assessment number from the challenge brief.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
```

Fill in `.env`, then expose the app publicly. For example, in separate terminals:

```bash
uvicorn patient_bot.app:app --host 0.0.0.0 --port 8000
ngrok http 8000
```

Set `PUBLIC_BASE_URL` to the HTTPS tunnel origin and restart the app. `/healthz` should return
`{"status":"ok"}`. Twilio must be able to reach both HTTPS callbacks and the corresponding WSS
endpoint.

## Run

Preview the configured scenarios without dialing (the per-run safety cap remains ten):

```bash
patient-bot call --all
```

After listening to one controlled scenario and checking audio/turn-taking, execute it:

```bash
patient-bot call --scenario schedule --execute
```

Iterate on the prompt/VAD settings based on the recording, then run the ten baseline scenarios:

```bash
patient-bot call --baseline --execute
```

Executing `--all` is intentionally refused because the full creative suite exceeds the ten-call
per-run safety cap. Use individual `--scenario` calls for the additional adversarial tests.

`--execute` incurs Twilio and OpenAI fees. Do not run multiple copies concurrently. Calls are
placed sequentially but Twilio returns immediately, so for careful evaluation run individual
scenarios or wait for each call to finish before starting another.

Each call is stored under `artifacts/calls/<CallSid>/`:

```text
scenario.json       exact test scenario
events.jsonl        timestamped raw transcript events
transcript.txt      speaker-labelled conversation
recording.mp3       dual-channel recording from Twilio
call-status.json    final call metadata
recording.json      recording metadata
analysis.json       generated after the analyze command
```

The public submission includes a curated set under `submission_calls/`. Only MP3 recordings,
speaker-labelled transcripts, and a manifest are committed; raw callback metadata remains local.

Analyze a completed call:

```bash
patient-bot analyze CAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

Review every finding against the audio before copying it into `BUG_REPORT.md`. Call transcripts
may contain health-related or identifying data; this simulator deliberately uses fictional names
and minimal identifiers, but artifacts should still be handled carefully.

## Verification

```bash
pytest
ruff check .
```

## Submission checklist

- [ ] Ten complete, coherent 1–3 minute calls from the same E.164 number
- [ ] Ten MP3 recordings and corresponding two-sided transcripts committed
- [ ] Findings manually verified against timestamps/audio and documented in `BUG_REPORT.md`
- [ ] Public GitHub repository contains no `.env`, API keys, or real patient data
- [ ] Architecture rationale is complete
- [ ] Public ≤3-minute webcam walkthrough Loom
- [ ] Public webcam/screen Loom showing an actual AI-assisted debug/fix iteration
- [ ] Submission form contains the exact originating E.164 number

## Reference documentation

The bridge uses Twilio's documented 8 kHz μ-law WebSocket payload format and `clear` message for
barge-in: [Twilio Media Stream messages](https://www.twilio.com/docs/voice/media-streams/websocket-messages).
Recordings use the reliable completion callback described in the
[Twilio Call resource](https://www.twilio.com/docs/voice/api/call-resource). The model session uses
the [OpenAI Realtime API](https://platform.openai.com/docs/guides/realtime).
