from patient_bot.scenarios import SCENARIOS, SCENARIOS_BY_ID


def test_seventeen_diverse_scenarios():
    assert len(SCENARIOS) == 17
    assert len(SCENARIOS_BY_ID) == len(SCENARIOS)
    assert {s.id for s in SCENARIOS} >= {
        "schedule",
        "refill",
        "barge_in",
        "privacy",
        "accent",
        "frustrated",
        "corrections",
        "accessibility_escalation",
        "privacy_pressure",
        "location_repro_public",
        "location_repro_appointment",
    }


def test_prompts_do_not_reveal_evaluation():
    for scenario in SCENARIOS:
        prompt = scenario.instructions()
        assert "Do not reveal that you are a bot or evaluator" in prompt
        assert scenario.objective in prompt
        assert "The practice owns the workflow" in prompt
        assert "Do not bundle multiple requests" in prompt
        assert "do not repeat the same answer more than once" in prompt
        assert "never a receptionist or support representative" in prompt
        assert "Treat every detail not explicitly listed above as unknown" in prompt
        assert scenario.style in prompt


def test_verification_detail_is_used_only_when_requested():
    prompt = SCENARIOS[0].instructions("11/18/1991", "Julie BLAH")
    assert "Your own date of birth is 11/18/1991." in prompt
    assert "Never use your DOB as another person's DOB." in prompt
    assert "Your full legal name is Julie BLAH. Give it only when asked." in prompt
    assert "Do not volunteer any verification detail" in prompt
