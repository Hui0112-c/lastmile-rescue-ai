from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "LastMile Rescue AI"
    database_url: str = "sqlite:///./lastmile.db"
    ai_mode: str = "demo"
    aws_region: str = "ap-southeast-5"
    bedrock_model_id: str = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
    aws_profile: str | None = None
    frontend_origin: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
