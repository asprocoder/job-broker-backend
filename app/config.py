import os


class Settings:

    APP_NAME = "Job Broker"

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "sqlite:///./job_broker.db"
    )

    API_PREFIX = "/api"


settings = Settings()