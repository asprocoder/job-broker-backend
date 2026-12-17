import os


class Settings:

    APP_NAME = "Job Broker"

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "sqlite:///./job_broker.db"
    )

    API_PREFIX = "/api"

    IDLE_TIMEOUT_MINUTES = int(
        os.getenv("IDLE_TIMEOUT_MINUTES", "10")
    )

    MAX_NODES = int(
        os.getenv("MAX_NODES", "10")
    )

    MIN_BILLING_MINUTES = int(
        os.getenv("MIN_BILLING_MINUTES", "10")
    )


settings = Settings()