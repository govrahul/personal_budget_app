from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Personal Budget App"
    database_url: str = "sqlite:///./budget.db"
    api_auth_token: str = "dev-local-token"

    plaid_client_id: str = ""
    plaid_secret: str = ""
    plaid_env: str = "production"

    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_claim_email: str = "mailto:you@example.com"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()