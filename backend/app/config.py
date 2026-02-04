from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./treasury.db"
    storage_path: str = "./storage"

    class Config:
        env_prefix = ""
        case_sensitive = False


settings = Settings()
