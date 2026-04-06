import os
from dotenv import load_dotenv

load_dotenv()

# Securely fetch API keys
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not NVIDIA_API_KEY:
    raise ValueError("NVIDIA_API_KEY is missing. Please check your .env file.")
if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY is missing. Please check your .env file.")

DB_PATH = "data/suppliers.db"