import os


def database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        if os.getenv("APP_ENV", "development") == "production":
            raise RuntimeError("DATABASE_URL must be set when APP_ENV=production")
        return "sqlite:///campuspulse.db"  # relative to the Flask instance folder
    # Use the psycopg (v3) driver for the usual PostgreSQL URL forms.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


class Config:
    def __init__(self):
        self.SQLALCHEMY_DATABASE_URI = database_url()
        self.SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
        self.MAX_CONTENT_LENGTH = 64 * 1024
        self.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
