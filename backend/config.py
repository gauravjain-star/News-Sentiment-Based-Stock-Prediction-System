import os
from dotenv import load_dotenv

load_dotenv()

FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "demo")
FINNHUB_BASE_URL = "https://finnhub.io/api/v1"

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "stock_signal")

JWT_SECRET = os.getenv("JWT_SECRET", "dev_secret_change_me")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", 10080))

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "")

BULLISH_THRESHOLD = float(os.getenv("BULLISH_THRESHOLD", 30))
BEARISH_THRESHOLD = float(os.getenv("BEARISH_THRESHOLD", -30))

ATR_PERIOD = 14
STOP_LOSS_ATR_MULTIPLIER = 1.5
TARGET_ATR_MULTIPLIER = 3.0
MAX_POSITION_PCT = 0.05
KELLY_FRACTION = 0.5
RECENCY_HALF_LIFE_HOURS = 48

PIPELINE_HOUR_UTC = 13
PIPELINE_MINUTE_UTC = 30
OTP_EXPIRE_MINUTES = 10
