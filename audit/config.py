"""Settings for the StockSense audit toolkit. Edit the TODO values."""
import os

# ---- Your running backend -------------------------------------------------
BASE_URL = os.getenv("STOCKSENSE_URL", "http://localhost:8000")
# Copy the Bearer token from your browser (DevTools > Network > any /api request
# > Request Headers > Authorization) or leave empty if demo mode needs none.
AUTH_TOKEN = os.getenv("STOCKSENSE_TOKEN", "")

# ---- Supabase (only needed to read chat_history evidence and to push results)
SUPABASE_URL = os.getenv("SUPABASE_URL", "")            # https://xxxx.supabase.co
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")  # keep secret, never commit

# ---- Groq (only for the optional AI reviewer) -----------------------------
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

# ---- The 10 new portfolios (sector names match your sector_type enum) -----
PORTFOLIOS = [
    {"label": "P01", "strategy": "conservative", "budget": 2000,  "sectors": ["technology"],       "shariah": False},
    {"label": "P02", "strategy": "balanced",     "budget": 5000,  "sectors": ["technology"],       "shariah": False},
    {"label": "P03", "strategy": "aggressive",   "budget": 10000, "sectors": ["technology"],       "shariah": False},
    {"label": "P04", "strategy": "conservative", "budget": 5000,  "sectors": ["pharmaceuticals"],  "shariah": False},
    {"label": "P05", "strategy": "balanced",     "budget": 2000,  "sectors": ["pharmaceuticals"],  "shariah": False},
    {"label": "P06", "strategy": "aggressive",   "budget": 5000,  "sectors": ["renewable_energy"], "shariah": False},
    {"label": "P07", "strategy": "balanced",     "budget": 10000, "sectors": ["renewable_energy"], "shariah": False},
    {"label": "P08", "strategy": "balanced",     "budget": 5000,  "sectors": ["healthcare"],       "shariah": False},
    {"label": "P09", "strategy": "conservative", "budget": 10000, "sectors": [],                   "shariah": False},  # multi-sector
    {"label": "P10", "strategy": "balanced",     "budget": 5000,  "sectors": ["technology"],       "shariah": True},
]

# Question templates. {t} is replaced by a ticker from the portfolio.
QUESTIONS = {
    "why":    "Why did you pick {t}?",
    "news":   "What's the latest news on {t}?",
    "model":  "What does the model say about {t}?",
    "safe":   "Is {t} safe for a beginner?",
    "advice": "Should I buy more {t}?",
}
QUESTIONS_PER_PORTFOLIO = 3   # randomly chosen from the 5 types above
SEED = 42

# Stock universe actually seeded in your database (0003 + 0007 migrations).
UNIVERSE = {
    "AAPL","MSFT","NVDA","GOOGL","AVGO","ORCL","ADBE","CRM","AMD","CSCO",
    "JNJ","UNH","LLY","PFE","ABBV","MRK","TMO","ABT","AMGN","ISRG",
    "NEE","ENPH","FSLR","SEDG","RUN","BEP","CWEN","ORA",
    "BMY","NVO","AZN","NVS","GILD","REGN","VRTX","SNY",
}

# ---- Added after reading your /docs ---------------------------------------
# Only needed in demo mode (no login token): the chat endpoint's ?user_id= query value.
DEMO_USER_ID = os.getenv("STOCKSENSE_USER_ID", "")
# Seconds to wait after each chat call so chat_history is written before we read it.
CHAT_PAUSE = float(os.getenv("AUDIT_PAUSE", "1.5"))

# Max wrong versions to create (keeps labelling manageable: ~40 real + 20 wrong = 60 cases).
MAX_DISTORTED = 20
