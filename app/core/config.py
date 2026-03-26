from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # =====================================================
    # APPLICATION SETTINGS
    # =====================================================

    APP_NAME: str = "Real Estate Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    API_V1_PREFIX: str = "/api/v1"

    # =====================================================
    # DATABASE
    # =====================================================

    DATABASE_URL: str = "postgresql+asyncpg://postgres:Vijayram7@localhost:5432/team1_A"

    # =====================================================
    # AUTHENTICATION
    # =====================================================

    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # =====================================================
    # OTP SETTINGS
    # =====================================================

    OTP_EXPIRE_MINUTES: int = 10
    OTP_LENGTH: int = 6
    OTP_MAX_ATTEMPTS: int = 5

    # =====================================================
    # EMAIL SETTINGS
    # =====================================================

    EMAIL_SERVICE: str = "smtp"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587

    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    EMAIL_FROM: str = "noreply@realestate.com"

    # =====================================================
    # CORS
    # =====================================================

    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000"
    ]

    # =====================================================
    # RATE LIMIT
    # =====================================================

    RATE_LIMIT_PER_MINUTE: int = 100

    # =====================================================
    # ALLOWED STATES (FIXED ✅)
    # =====================================================

    ALLOWED_STATES: str = "telangana,andhra_pradesh"

    @property
    def allowed_states_list(self) -> List[str]:
        return [state.strip() for state in self.ALLOWED_STATES.split(",") if state]

    # =====================================================
    # Pydantic Config (FIXED FOR V2 ✅)
    # =====================================================

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="allow"
    )


# =====================================================
# SETTINGS INSTANCE
# =====================================================

settings = Settings()


# =====================================================
# MODULE → REQUIRED DOCUMENT MAPPING
# =====================================================

MODULE_DOCUMENT_MAP = {
    "ownership": ["SALE_DEED"],
    "encumbrance": ["ENCUMBRANCE_CERTIFICATE"],
    "rera": ["RERA_CERTIFICATE"],
    "municipal": ["LAYOUT_APPROVAL"],
    "utility": ["UTILITY_BILL"],
}