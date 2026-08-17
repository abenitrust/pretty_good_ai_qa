# Loom recording outlines

These are speaking prompts, not a script to read verbatim. Both required videos should use your own
voice and webcam, remain public, and show the exact commit you submit.

## 1. Project walkthrough (target 2:30–2:50)

**0:00–0:20 — Outcome.** State that the bot made ten coherent patient calls to the assessment
number and show the artifact folders. Play a short exchange with natural turn-taking.

**0:20–0:55 — Architecture.** Show `ARCHITECTURE.md`: Twilio call → bidirectional μ-law stream →
OpenAI Realtime → Twilio playback; independent dual-channel recording; transcription events and
post-call analysis. Explain why direct audio avoids a slow ASR/LLM/TTS chain.

**0:55–1:35 — Decision quality.** Show two scenario definitions and the destination guard. Explain
goal-oriented scenarios, adaptation instead of rigid scripts, one intentional barge-in test, dry-run
default, three-minute cap, and why automated findings require audio verification.

**1:35–2:15 — Evidence and iteration.** Compare an early recording with a later one. Describe one
specific observed problem, the measured/prompt change, and the result. Show a transcript alongside
the audio, then one high-value report entry.

**2:15–2:45 — Run and tradeoffs.** Demonstrate the dry run and tests. Name the biggest remaining
limitation and what you would productionize (secure storage, retention, queues, tracing).

## 2. AI-assisted debugging (target 2–3 minutes)

Record a real iteration; do not stage a fake success. A good compact sequence:

1. Play or show the failure (for example, patient audio is cut off or an agent turn is mislabeled).
2. Give the AI a focused prompt with evidence: relevant event sequence, expected behavior, and a
   request to diagnose before editing.
3. Ask it to propose the smallest fix and a regression test, naming constraints such as preserving
   Twilio's 8 kHz μ-law format.
4. Review its hypothesis aloud; accept or correct it based on the evidence.
5. Apply the change, run the targeted test, and replay/re-run one call if needed.
6. Close with what changed, how you verified it, and what uncertainty remains.

Example prompt: “The attached event slice shows `speech_started` 180 ms after patient playback
begins, but Twilio still plays about two seconds of buffered audio. Diagnose from these events and
the bridge code. Do not edit yet. Identify the protocol-level cause, then propose the smallest fix
and a regression test.”
