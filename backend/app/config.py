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

# --- Genie agent LLM (any OpenAI-compatible chat/completions endpoint with tool calling) ---
GENIE_MODE = os.environ.get("GENIE_MODE", "auto")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
LLM_API_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("GEMINI_API_KEY", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "gemini-2.5-flash")
LLM_REASONING_EFFORT = os.environ.get("LLM_REASONING_EFFORT", "")  # "", "none", "low", "medium", "high"
# USD per 1M tokens, used only for the eval cost estimate. Set to your model's real pricing.
LLM_PRICE_IN = float(os.environ.get("LLM_PRICE_IN", "0.30"))
LLM_PRICE_OUT = float(os.environ.get("LLM_PRICE_OUT", "2.50"))
# The agent talks to the MCP server over HTTP like any other client. Default: this same process.
MCP_INTERNAL_URL = os.environ.get("MCP_INTERNAL_URL", f"http://127.0.0.1:{os.environ.get('PORT', '8000')}/mcp")
# Restaurant descriptions are untrusted; by default the agent never sees them at all.
AGENT_SHOW_DESCRIPTIONS = os.environ.get("AGENT_SHOW_DESCRIPTIONS", "0") == "1"
CHAT_TURNS_PER_10_MIN = int(os.environ.get("CHAT_TURNS_PER_10_MIN", "40"))

# Delivery model: travel = distance / speed + fixed handoff overhead.
COURIER_SPEED_KMPH = 20.0
HANDOFF_MINUTES = 5
