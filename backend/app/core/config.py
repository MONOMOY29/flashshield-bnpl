from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Mandate Intelligence + Recovery API"
    database_url: str = "sqlite:///./mandate_intel.db"
    jwt_secret_key: str = "change-me-in-local-env-file-32-bytes-minimum"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120
    approval_token_expire_minutes: int = 10
    recovery_ring_url: str | None = None
    recovery_ring_timeout_seconds: float = 5.0

    # Seeded demo accounts (configured in local .env only; never committed)
    demo_user_password: str = ""
    demo_analyst_password: str = ""
    demo_admin_password: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
