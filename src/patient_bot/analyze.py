import json

from openai import OpenAI

from .config import Settings
from .storage import CallStore

ANALYSIS_PROMPT = """You are a rigorous QA reviewer for a medical-practice voice agent.
Analyze the transcript, distinguishing the simulated PATIENT from the system under test, AGENT.
Report only material, evidence-supported issues. Consider factual consistency, task completion,
privacy, safety, overclaiming, confirmation quality, turn-taking, and conversational coherence.
Do not call missing information a bug if the transcript cannot establish it. Return JSON with keys:
summary (string), outcome (completed|partial|failed), and issues (array). Each issue must contain
title, severity (critical|high|medium|low), evidence (exact short excerpt), turn_index, details,
expected_behavior, and confidence (0..1)."""


def analyze_call(settings: Settings, store: CallStore, call_sid: str) -> dict:
    transcript = store.transcript(call_sid)
    response = OpenAI(api_key=settings.openai_api_key).responses.create(
        model=settings.openai_analysis_model,
        input=[
            {"role": "developer", "content": ANALYSIS_PROMPT},
            {"role": "user", "content": json.dumps(transcript, ensure_ascii=False)},
        ],
        text={"format": {"type": "json_object"}},
    )
    result = json.loads(response.output_text)
    store.write_json(call_sid, "analysis.json", result)
    return result
