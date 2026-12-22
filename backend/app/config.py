import os

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./twiggy.db")
# Neon/Heroku style URLs sometimes start with postgres://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

ORDER_STEP_SECONDS = [int(x) for x in os.environ.get("ORDER_STEP_SECONDS", "20,40,90,120").split(",")]
CONFIRMATION_TTL_SECONDS = int(os.environ.get("CONFIRMATION_TTL_SECONDS", "600"))
HIGH_VALUE_THRESHOLD = float(os.environ.get("HIGH_VALUE_THRESHOLD", "2000"))
ENABLE_EVAL_TOKEN = os.environ.get("ENABLE_EVAL_TOKEN", "1") == "1"
DATASET_DIR = os.environ.get("DATASET_DIR", "./data")

# Delivery model: travel = distance / speed + fixed handoff overhead.
COURIER_SPEED_KMPH = 20.0
HANDOFF_MINUTES = 5
