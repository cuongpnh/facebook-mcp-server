import os
from dotenv import load_dotenv

load_dotenv()

# Facebook Graph API setup
# v25.0 released 2026-02-18. Override with FACEBOOK_GRAPH_API_VERSION in .env if needed.
GRAPH_API_VERSION = os.getenv("FACEBOOK_GRAPH_API_VERSION", "v25.0")
PAGE_ACCESS_TOKEN = os.getenv("FACEBOOK_ACCESS_TOKEN")
PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")
GRAPH_API_BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

# Optional: only needed for token tools (check_token_status) and refresh_token.py
APP_ID = os.getenv("FACEBOOK_APP_ID")
APP_SECRET = os.getenv("FACEBOOK_APP_SECRET")

REQUEST_TIMEOUT = int(os.getenv("FACEBOOK_REQUEST_TIMEOUT", "30"))
