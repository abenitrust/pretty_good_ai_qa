from patient_bot.storage import CallStore


def test_transcript_contains_both_sides(tmp_path):
    store = CallStore(tmp_path)
    store.append_event("CA123", {"kind": "turn", "role": "patient", "text": "Hello"})
    store.append_event("CA123", {"kind": "turn", "role": "agent", "text": "How can I help?"})
    path = store.write_transcript("CA123")
    assert path.read_text() == "PATIENT: Hello\n\nAGENT: How can I help?\n"
