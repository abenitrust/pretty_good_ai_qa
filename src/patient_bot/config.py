from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ASSESSMENT_NUMBER = "+18054398008"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    public_base_url: str = ""
    test_phone_number: str = ASSESSMENT_NUMBER
    max_calls_per_run: int = Field(default=10, ge=1, le=10)
    max_call_seconds: int = Field(default=180, ge=30, le=300)
    data_dir: Path = Path("artifacts")
    openai_realtime_model: str = "gpt-realtime"
    openai_analysis_model: str = "gpt-5-mini"
    openai_voice: str = "marin"
    verify_twilio_signatures: bool = True
    patient_full_name: str = ""
    patient_date_of_birth: str = ""

    @field_validator("test_phone_number")
    @classmethod
    def assessment_number_only(cls, value: str) -> str:
        if value != ASSESSMENT_NUMBER:
            raise ValueError(f"destination is locked to {ASSESSMENT_NUMBER}")
        return value

    @field_validator("public_base_url")
    @classmethod
    def normalize_origin(cls, value: str) -> str:
        return value.rstrip("/")

    @property
    def calls_dir(self) -> Path:
        return self.data_dir / "calls"

    def require_runtime_secrets(self) -> None:
        missing = [
            name
            for name in (
                "openai_api_key",
                "twilio_account_sid",
                "twilio_auth_token",
                "twilio_from_number",
                "public_base_url",
            )
            if not getattr(self, name)
        ]
        if missing:
            raise RuntimeError("Missing required settings: " + ", ".join(missing))
