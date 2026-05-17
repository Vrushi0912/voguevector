from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "VogueVector"
    API_V1_STR: str = "/api/v1"
    
    # MongoDB connection details
    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "voguevector_db"
    
    # Redis configuration
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Security
    JWT_SECRET_KEY: str = "YOUR_SUPER_SECRET_KEY_CHANGE_IN_PROD"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000", "https://voguevector.com"]

    class Config:
        env_file = ".env"

settings = Settings()
