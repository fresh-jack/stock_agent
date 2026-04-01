import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", 6379))

    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", 3306))
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB: str = os.getenv("MYSQL_DB", "stock_agent")

    DOUBAO_API_KEY: str = os.getenv("DOUBAO_API_KEY", "")

    APP_ENV: str = os.getenv("APP_ENV", "dev")


settings = Settings()