# Architecture

The runner asks Twilio to make an outbound call from one configured number to a destination that is
both hard-coded and validated. Twilio fetches signed TwiML from FastAPI and opens a bidirectional
Media Stream. The server forwards Twilio's native 8 kHz μ-law chunks to an OpenAI Realtime session
and returns the model's μ-law audio without transcoding. Server VAD handles ordinary turn-taking;
when the system under test begins speaking during simulated-patient playback, the bridge truncates
the model response and clears Twilio's audio buffer so interruption behavior stays conversational.
Each Realtime transcription event is stored immediately, while Twilio independently creates a
dual-channel recording and posts it after processing. That independent recording is the source of
truth for judging voice quality; live transcripts are useful evidence but can contain ASR errors.

I chose a direct Realtime bridge over a transcription → text LLM → TTS pipeline because the primary
evaluation criterion is coherent voice interaction, and the extra services would add latency and
more turn-boundary failure modes. I chose Twilio because one service can originate, stream, cap, and
record calls, while its callback model makes artifacts reproducible. Scenarios are goal-oriented
rather than scripted utterance lists, letting the patient adapt to the agent while still testing
specific boundaries. A separate post-call model generates structured bug candidates, but a human
must validate each candidate against the recording before submission; this keeps fluent but
unsupported model judgments out of the final bug report. The intentionally small local filesystem
store makes the six-hour challenge easy to inspect and ship; a production version would use an
encrypted object store, queue callbacks, retention controls, and centralized tracing.
