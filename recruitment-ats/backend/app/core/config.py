from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://ats_user:ats_pass@localhost:5432/ats_db"
    database_sync_url: str = "postgresql://ats_user:ats_pass@localhost:5432/ats_db"

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"

    # Auth
    secret_key: str = "supersecretkey-change-in-production-min-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # App
    environment: str = "development"
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 10

    # Email inbound (IMAP)
    imap_host: str = ""
    imap_port: int = 993
    imap_user: str = ""
    imap_password: str = ""
    imap_mailbox: str = "INBOX"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


settings = Settings()
