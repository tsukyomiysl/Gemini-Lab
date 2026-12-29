from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config=SettingsConfigDict(env_file=".env")

    BASE_URL : str
    TEST_BASE_URL : str = Field(default="postgresql+psycopg:///test_db")
    GEMINI_API_KEY : str
    SECRET_KEY : str
    TOKEN_EXPIRE_MINUTES : int = 20160
    ALGORITHM : str
    GEMINI_MODEL : str
    GEMINI_EXPECTATION_SECONDS : int = 300
    ROLES : dict[str , str] = {"person" : "user", "model" : "model"} 


settings = Settings()