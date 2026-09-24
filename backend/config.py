from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    OPENAI_API_KEY: str
    API_KEY: str  # For internal API authentication
    
    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()  # type: ignore[call-arg]
