import os
from dataclasses import dataclass, field
from functools import lru_cache

LOCAL_JWT_SECRET = "dev-only-change-me-32-characters-minimum"
EXAMPLE_JWT_SECRET = "change-this-local-secret-key-before-production"


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str = "AVA Club Service"
    app_env: str = "local"
    debug: bool = False
    api_prefix: str = "/api/v1"
    database_url: str = field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/ava_club",
        repr=False,
    )
    jwt_secret_key: str = field(
        default=LOCAL_JWT_SECRET,
        repr=False,
    )
    jwt_access_token_ttl_minutes: int = 30

    def __post_init__(self) -> None:
        if self.app_env == "local":
            return
        if self.jwt_secret_key in {LOCAL_JWT_SECRET, EXAMPLE_JWT_SECRET} or (
            len(self.jwt_secret_key.encode()) < 32 or not self.jwt_secret_key.strip()
        ):
            raise ValueError(
                "Set a unique JWT_SECRET_KEY with at least 32 bytes outside local mode"
            )


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "AVA Club Service"),
        app_env=os.getenv("APP_ENV", "local"),
        debug=_as_bool(os.getenv("APP_DEBUG", "false")),
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/ava_club",
        ),
        jwt_secret_key=os.getenv("JWT_SECRET_KEY", LOCAL_JWT_SECRET),
        jwt_access_token_ttl_minutes=int(os.getenv("JWT_ACCESS_TOKEN_TTL_MINUTES", "30")),
    )
