import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import List

# Search for .env in current dir or backend/ or project root
current_dir = Path(__file__).resolve().parent
possible_env_paths = [
    current_dir.parent / ".env",          # backend/.env
    current_dir.parent.parent / ".env",   # project_root/.env
    Path.cwd() / ".env",
    Path.cwd() / "backend" / ".env"
]

for p in possible_env_paths:
    if p.exists():
        load_dotenv(dotenv_path=p, override=True)
        break

class Settings(BaseSettings):
    model_config = ConfigDict(
        env_file=(".env", "backend/.env", str(current_dir.parent / ".env")),
        extra="ignore"
    )

    MONDAY_API_TOKEN: str = ""
    DEALS_BOARD_ID: str = ""
    WORK_ORDERS_BOARD_ID: str = ""
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    CORS_ORIGINS: str = "*"
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    @property
    def cors_origin_list(self) -> List[str]:
        if self.CORS_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

settings = Settings()
