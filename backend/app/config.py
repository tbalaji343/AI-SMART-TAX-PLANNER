from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
IS_SERVERLESS = bool(os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"))
DATA_DIR = Path("/tmp/smarttax_data") if IS_SERVERLESS else BASE_DIR / "data"
REPORTS_DIR = DATA_DIR / "reports"
DATA_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Smart Tax Planner & Optimizer"
    APP_ENV: str = "development"
    DEFAULT_FINANCIAL_YEAR: str = "2026-27"

    # Security
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Database (SQLite by default; supports hosted PostgreSQL URLs like Neon/Supabase)
    DATABASE_URL: str = f"sqlite:///{(DATA_DIR / 'tax_planner.db').as_posix()}"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    # Optional AI provider configuration (backend-only, never exposed to frontend)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"

    # Demo seeding
    ENABLE_DEMO_USER: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        vercel_url = os.environ.get("VERCEL_URL", "").strip()
        if vercel_url:
            origins.append(f"https://{vercel_url}")
        return origins

    @property
    def resolved_jwt_secret(self) -> str:
        if self.JWT_SECRET_KEY and len(self.JWT_SECRET_KEY) >= 24:
            return self.JWT_SECRET_KEY
        # Persist a generated dev secret so tokens survive reloads without hardcoding
        secret_file = DATA_DIR / ".jwt_secret"
        try:
            if secret_file.exists():
                stored = secret_file.read_text(encoding="utf-8").strip()
                if len(stored) >= 24:
                    return stored
            generated = secrets.token_urlsafe(48)
            secret_file.write_text(generated, encoding="utf-8")
            return generated
        except OSError:
            return secrets.token_urlsafe(48)

    @property
    def active_ai_provider(self) -> str:
        if self.GEMINI_API_KEY.strip():
            return "gemini"
        if self.OPENAI_API_KEY.strip():
            return "openai"
        return "builtin"


@lru_cache
def get_settings() -> Settings:
    return Settings()
