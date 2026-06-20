# backend/app/settings.py
from pydantic_settings import BaseSettings, SettingsConfigDict
 
class Settings(BaseSettings):
    anthropic_api_key: str
    database_url: str
    temporal_address: str
    temporal_namespace: str
    temporal_task_queue: str
    langfuse_public_key: str
    langfuse_secret_key: str
    langfuse_host: str
 
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
 
settings = Settings()