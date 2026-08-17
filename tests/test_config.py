import pytest
from pydantic import ValidationError

from patient_bot.config import ASSESSMENT_NUMBER, Settings


def test_destination_is_hard_locked():
    assert Settings(test_phone_number=ASSESSMENT_NUMBER).test_phone_number == ASSESSMENT_NUMBER
    with pytest.raises(ValidationError):
        Settings(test_phone_number="+15555550199")


def test_call_limit_cannot_exceed_challenge_minimum_batch():
    with pytest.raises(ValidationError):
        Settings(max_calls_per_run=11)
