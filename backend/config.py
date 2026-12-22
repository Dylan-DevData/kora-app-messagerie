from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    database_url: str = "postgresql+psycopg://koneya:koneya_local@localhost:5432/koneya"
    secret_key: str = "local-development-key-change-me-please"
    environment: str = "development"
    frontend_origin: str = "http://localhost:3000"
    matrix_homeserver_url: str | None = None
    matrix_server_name: str | None = None
    matrix_registration_shared_secret: str | None = None

    @property
    def matrix_enabled(self) -> bool:
        return bool(self.matrix_homeserver_url and self.matrix_server_name and self.matrix_registration_shared_secret)

settings = Settings()
