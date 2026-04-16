import tempfile
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    telegram_bot_token: str = Field(..., alias="TELEGRAM_BOT_TOKEN")
    webhook_url: Optional[str] = Field(default=None, alias="WEBHOOK_URL")
    postgres_dsn: str = Field(..., alias="POSTGRES_DSN")
    gsheets_doc_id: str = Field(..., alias="GSHEETS_DOC_ID")
    gsheets_credentials_json: str = Field(..., alias="GSHEETS_CREDENTIALS_JSON")

    openai_api_key: str = Field(..., alias="OPENAI_API_KEY")
    openai_base_url: Optional[str] = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")

    app_base_url: Optional[str] = Field(default=None, alias="APP_BASE_URL")
    host: str = Field(default="0.0.0.0", alias="APP_HOST")
    port: int = Field(default=8000, alias="APP_PORT")
    log_level: str = Field(default="info", alias="APP_LOG_LEVEL")

    @property
    def gsheets_credentials_path(self) -> Path:
        raw = self.gsheets_credentials_json
        if Path(raw).exists():
            return Path(raw)
        tmp_dir = Path(tempfile.gettempdir())
        tmp_path = tmp_dir / "gsheets_creds.json"
        tmp_path.write_text(raw, encoding="utf-8")
        return tmp_path

def get_settings() -> Settings:
    return Settings()