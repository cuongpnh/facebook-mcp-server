"""Turn a short-lived User token into a long-lived Page token and save it to .env.

A Page token obtained from a *long-lived* User token has no expiry date (it only
stops working if you change your password, lose admin rights on the Page, or
revoke the app). So you normally only need to run this once.

Usage:
    1. Go to https://developers.facebook.com/tools/explorer
       - pick your app, choose "Get User Access Token"
       - tick: pages_show_list, pages_manage_posts, pages_read_engagement,
               pages_manage_engagement, read_insights (+ pages_messaging for DMs)
       - copy the token
    2. Put FACEBOOK_APP_ID, FACEBOOK_APP_SECRET and FACEBOOK_PAGE_ID in .env
    3. Run:  python refresh_token.py <short_lived_user_token>
"""
import sys
import requests
from dotenv import set_key

from config import APP_ID, APP_SECRET, PAGE_ID, GRAPH_API_BASE_URL, REQUEST_TIMEOUT

ENV_FILE = ".env"


def _get(endpoint: str, params: dict) -> dict:
    r = requests.get(f"{GRAPH_API_BASE_URL}/{endpoint}", params=params, timeout=REQUEST_TIMEOUT)
    data = r.json()
    if "error" in data:
        sys.exit(f"Graph API error on /{endpoint}: {data['error'].get('message')}")
    return data


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if not (APP_ID and APP_SECRET and PAGE_ID):
        sys.exit("Set FACEBOOK_APP_ID, FACEBOOK_APP_SECRET and FACEBOOK_PAGE_ID in .env first.")

    short_token = sys.argv[1].strip()

    # 1. short-lived user token -> long-lived user token (~60 days)
    long_user = _get("oauth/access_token", {
        "grant_type": "fb_exchange_token",
        "client_id": APP_ID,
        "client_secret": APP_SECRET,
        "fb_exchange_token": short_token,
    })["access_token"]

    # 2. long-lived user token -> Page token (no expiry)
    accounts = _get("me/accounts", {"access_token": long_user, "fields": "id,name,access_token", "limit": 100})
    page = next((p for p in accounts.get("data", []) if p["id"] == PAGE_ID), None)
    if not page:
        names = ", ".join(f"{p['name']} ({p['id']})" for p in accounts.get("data", [])) or "none"
        sys.exit(f"Page {PAGE_ID} not found for this user. Pages available: {names}")

    # 3. verify and save
    info = _get("debug_token", {"input_token": page["access_token"], "access_token": f"{APP_ID}|{APP_SECRET}"})["data"]
    expires = info.get("expires_at", 0)
    set_key(ENV_FILE, "FACEBOOK_ACCESS_TOKEN", page["access_token"])

    print(f"Saved Page token for '{page['name']}' to {ENV_FILE}.")
    print("Expires: never" if not expires else f"Expires at (unix): {expires}")
    print("Scopes:", ", ".join(info.get("scopes", [])))


if __name__ == "__main__":
    main()
