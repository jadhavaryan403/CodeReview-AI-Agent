import os

from dotenv import load_dotenv

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "CodeReview AI")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./codereview.db")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
MAX_FILES = 30
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")
MAX_CONTEXT_CHARS = 12000
SECRET_KEY = os.getenv("SECRET_KEY", "")
