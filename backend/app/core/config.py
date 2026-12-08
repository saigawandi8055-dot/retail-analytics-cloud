from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Retail Analytics Cloud"
    APP_ENV: str = "development"
    SECRET_KEY: str = "dev-secret-key-change-in-production-32chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    GUEST_RETENTION_HOURS: int = 24

    BACKEND_CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    DATABASE_URL: str = "sqlite:///./retail_analytics.db"
    STORAGE_MODE: str = "local"
    LOCAL_STORAGE_PATH: str = "./storage"

    # Optional Supabase integration
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_STORAGE_BUCKET: str = "datasets"

    # AI Assistant Providers (Server-side only — never expose to frontend)
    AI_PRIMARY_PROVIDER: str = "gemini"
    AI_SECONDARY_PROVIDER: str = "groq"
    AI_TIMEOUT_SECONDS: float = 25.0
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # AI Usage Limits (Per-workspace hourly caps)
    AI_GUEST_MAX_MESSAGES_PER_HOUR: int = 30
    AI_REGISTERED_MAX_MESSAGES_PER_HOUR: int = 200

    # Dataset Usage Limits (Application-level configurable defaults)
    GUEST_MAX_FILE_SIZE_MB: int = 10
    GUEST_MAX_ROWS: int = 100000
    GUEST_MAX_DATASETS: int = 3
    REGISTERED_MAX_FILE_SIZE_MB: int = 50
    REGISTERED_MAX_ROWS: int = 500000
    REGISTERED_MAX_DATASETS: int = 20

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.BACKEND_CORS_ORIGINS.split(",") if o.strip()]

    @property
    def storage_dir(self) -> Path:
        p = Path(self.LOCAL_STORAGE_PATH)
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()
