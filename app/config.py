from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./clinic.db"
    session_secret_key: str = "dev-secret-change-me"  # fallback default

    class Config:
        env_file = ".env"
        extra = "forbid"  # reject unknown env vars to avoid mistakes


# Instantiate once and import everywhere
settings = Settings()
