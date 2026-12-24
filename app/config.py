from typing import Literal, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    # signs the login tokens; keep it secret and long (the server refuses to start without it)
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 60

    # the login token travels in a cookie that JavaScript cannot read
    cookie_name: str = "access_token"
    # True = the browser sends the cookie only over https (localhost counts as secure in
    # Chrome, Edge and Firefox). Set COOKIE_SECURE=false in .env only for plain-http testing.
    cookie_secure: bool = True
    # "lax": the cookie is not sent on requests started by another site (CSRF protection).
    # This assumes the web client and the API are served from the same site.
    cookie_samesite: Literal["lax", "strict"] = "lax"

    # addresses of web clients that may call the API saved in the environment
    client_origins: list[str] = ["http://localhost:5500"]

    # request and error logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    # a file to write the log to as well as the console, for example logs/app.log
    log_file: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()