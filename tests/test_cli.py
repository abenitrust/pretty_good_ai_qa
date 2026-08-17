import pytest

from patient_bot.cli import place_calls
from patient_bot.config import ASSESSMENT_NUMBER, Settings
from patient_bot.scenarios import SCENARIOS


def test_dry_run_needs_no_credentials_and_shows_locked_destination(capsys):
    place_calls(Settings(), ["schedule"], execute=False)
    output = capsys.readouterr().out
    assert ASSESSMENT_NUMBER in output
    assert "Dry run only" in output


def test_dry_run_can_preview_every_scenario(capsys):
    place_calls(Settings(), [scenario.id for scenario in SCENARIOS], execute=False)
    output = capsys.readouterr().out
    assert SCENARIOS[-1].id in output
    assert "Dry run only" in output


def test_execute_still_enforces_ten_call_safety_limit():
    with pytest.raises(SystemExit, match="limit is 10"):
        place_calls(Settings(), [scenario.id for scenario in SCENARIOS], execute=True)
