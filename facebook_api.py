import json
import os
import requests
from typing import Any
from config import (
    GRAPH_API_BASE_URL, GRAPH_API_VERSION, PAGE_ID, PAGE_ACCESS_TOKEN,
    APP_ID, APP_SECRET, REQUEST_TIMEOUT,
)

# Graph API error codes worth explaining to the agent/user
_ERROR_HINTS = {
    190: "Access token is invalid or expired. Generate a new Page token (see refresh_token.py) and update FACEBOOK_ACCESS_TOKEN in .env.",
    100: "Invalid parameter. For insights calls this usually means the metric was deprecated by Meta.",
    10: "Permission denied. Check the token has the required permissions (pages_manage_posts, pages_read_engagement, pages_manage_engagement, read_insights).",
    200: "Permission denied. Check the token has the required permissions and you are an admin/editor of the Page.",
    4: "App-level rate limit reached. Wait a bit and retry.",
    17: "User-level rate limit reached. Wait a bit and retry.",
    32: "Page-level rate limit reached. Wait a bit and retry.",
    613: "Rate limit reached. Wait a bit and retry.",
}


class FacebookAPI:
    # Generic Graph API request method
    def _request(self, method: str, endpoint: str, params: dict[str, Any], json: dict[str, Any] = None,
                 files: dict[str, Any] = None, timeout: int = REQUEST_TIMEOUT) -> dict[str, Any]:
        url = f"{GRAPH_API_BASE_URL}/{endpoint}"
        params = dict(params)
        params.setdefault("access_token", PAGE_ACCESS_TOKEN)
        try:
            response = requests.request(method, url, params=params, json=json, files=files, timeout=timeout)
        except requests.RequestException as e:
            return {"error": {"message": f"Network error calling Graph API: {e}", "type": "NetworkError"}}
        try:
            data = response.json()
        except ValueError:
            return {"error": {"message": f"Non-JSON response (HTTP {response.status_code})", "body": response.text[:500]}}
        err = data.get("error") if isinstance(data, dict) else None
        if err and err.get("code") in _ERROR_HINTS:
            err["hint"] = _ERROR_HINTS[err["code"]]
        return data

    def post_message(self, message: str) -> dict[str, Any]:
        return self._request("POST", f"{PAGE_ID}/feed", {"message": message})

    def reply_to_comment(self, comment_id: str, message: str) -> dict[str, Any]:
        return self._request("POST", f"{comment_id}/comments", {"message": message})

    def comment_on_post(self, post_id: str, message: str) -> dict[str, Any]:
        return self._request("POST", f"{post_id}/comments", {"message": message})

    def get_posts(self) -> dict[str, Any]:
        return self._request("GET", f"{PAGE_ID}/posts", {"fields": "id,message,created_time"})

    def get_comments(self, post_id: str) -> dict[str, Any]:
        return self._request("GET", f"{post_id}/comments", {"fields": "id,message,from,created_time"})

    def delete_post(self, post_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"{post_id}", {})

    def delete_comment(self, comment_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"{comment_id}", {})

    def hide_comment(self, comment_id: str) -> dict[str, Any]:
        """Hide a comment from the Page."""
        return self._request("POST", f"{comment_id}", {"is_hidden": True})

    def unhide_comment(self, comment_id: str) -> dict[str, Any]:
        """Unhide a previously hidden comment."""
        return self._request("POST", f"{comment_id}", {"is_hidden": False})

    def get_insights(self, post_id: str, metric: str, period: str = "lifetime") -> dict[str, Any]:
        return self._request("GET", f"{post_id}/insights", {"metric": metric, "period": period})

    def get_bulk_insights(self, post_id: str, metrics: list[str], period: str = "lifetime") -> dict[str, Any]:
        """Fetch several metrics in one call. If Meta rejects the batch (one bad metric
        fails the whole request), fall back to one call per metric so the valid ones
        still come back and the invalid ones are reported in `errors`."""
        result = self.get_insights(post_id, ",".join(metrics), period)
        if "error" not in result:
            return result
        data, errors = [], {}
        for m in metrics:
            r = self.get_insights(post_id, m, period)
            if "error" in r:
                errors[m] = r["error"].get("message")
            else:
                data.extend(r.get("data", []))
        out: dict[str, Any] = {"data": data}
        if errors:
            out["errors"] = errors
        return out

    def get_comment_count(self, post_id: str) -> int:
        data = self._request("GET", post_id, {"fields": "comments.summary(true).limit(0)"})
        return data.get("comments", {}).get("summary", {}).get("total_count", 0)

    def debug_token(self) -> dict[str, Any]:
        """Inspect the configured Page token (validity, expiry, scopes).
        Requires FACEBOOK_APP_ID and FACEBOOK_APP_SECRET."""
        if not (APP_ID and APP_SECRET):
            me = self._request("GET", "me", {"fields": "id,name"})
            return {
                "valid": "error" not in me,
                "page": me,
                "note": "Set FACEBOOK_APP_ID and FACEBOOK_APP_SECRET in .env to see expiry and scopes.",
            }
        return self._request("GET", "debug_token", {
            "input_token": PAGE_ACCESS_TOKEN,
            "access_token": f"{APP_ID}|{APP_SECRET}",
        })

    def post_image_to_facebook(self, image_url: str, caption: str) -> dict[str, Any]:
        params = {
            "url": image_url,
            "caption": caption
        }
        return self._request("POST", f"{PAGE_ID}/photos", params)

    def upload_unpublished_photo(self, path: str, temporary: bool = False) -> dict[str, Any]:
        """Upload a local image file to the Page without publishing it, so it can be
        attached to a feed post. `temporary` is required for photos in scheduled posts."""
        params: dict[str, Any] = {"published": "false"}
        if temporary:
            params["temporary"] = "true"
        with open(path, "rb") as f:
            return self._request("POST", f"{PAGE_ID}/photos", params,
                                 files={"source": (os.path.basename(path), f)},
                                 timeout=max(REQUEST_TIMEOUT, 120))

    def post_with_media(self, message: str, media_ids: list[str], publish_time: int = None) -> dict[str, Any]:
        params: dict[str, Any] = {
            "message": message,
            "attached_media": json.dumps([{"media_fbid": mid} for mid in media_ids]),
        }
        if publish_time is not None:
            params["published"] = "false"
            params["scheduled_publish_time"] = publish_time
        return self._request("POST", f"{PAGE_ID}/feed", params)

    def start_reel_upload(self) -> dict[str, Any]:
        """Phase 1 of a Reel upload: returns video_id and upload_url."""
        return self._request("POST", f"{PAGE_ID}/video_reels", {"upload_phase": "start"})

    def upload_reel_file(self, video_id: str, path: str) -> dict[str, Any]:
        """Phase 2: send the video bytes to Meta's resumable upload host."""
        url = f"https://rupload.facebook.com/video-upload/{GRAPH_API_VERSION}/{video_id}"
        headers = {
            "Authorization": f"OAuth {PAGE_ACCESS_TOKEN}",
            "offset": "0",
            "file_size": str(os.path.getsize(path)),
        }
        try:
            with open(path, "rb") as f:
                response = requests.post(url, headers=headers, data=f, timeout=max(REQUEST_TIMEOUT, 600))
        except requests.RequestException as e:
            return {"error": {"message": f"Network error uploading video: {e}", "type": "NetworkError"}}
        try:
            return response.json()
        except ValueError:
            return {"error": {"message": f"Non-JSON response (HTTP {response.status_code})", "body": response.text[:500]}}

    def finish_reel_upload(self, video_id: str, description: str, publish_time: int = None) -> dict[str, Any]:
        """Phase 3: publish the uploaded Reel now, or schedule it."""
        params: dict[str, Any] = {
            "upload_phase": "finish",
            "video_id": video_id,
            "description": description,
        }
        if publish_time is not None:
            params["video_state"] = "SCHEDULED"
            params["scheduled_publish_time"] = publish_time
        else:
            params["video_state"] = "PUBLISHED"
        return self._request("POST", f"{PAGE_ID}/video_reels", params)

    def get_video_status(self, video_id: str) -> dict[str, Any]:
        return self._request("GET", video_id, {"fields": "status,permalink_url,post_id"})

    def send_dm_to_user(self, user_id: str, message: str) -> dict[str, Any]:
        payload = {
            "recipient": {"id": user_id},
            "message": {"text": message},
            "messaging_type": "RESPONSE"
        }
        return self._request("POST", "me/messages", {}, json=payload)
    
    def update_post(self, post_id: str, new_message: str) -> dict[str, Any]:
        return self._request("POST", f"{post_id}", {"message": new_message})

    def schedule_post(self, message: str, publish_time: int) -> dict[str, Any]:
        params = {
            "message": message,
            "published": False,
            "scheduled_publish_time": publish_time,
        }
        return self._request("POST", f"{PAGE_ID}/feed", params)

    def get_page_fan_count(self) -> int:
        data = self._request("GET", f"{PAGE_ID}", {"fields": "fan_count"})
        return data.get("fan_count", 0)

    def get_post_share_count(self, post_id: str) -> int:
        data = self._request("GET", f"{post_id}", {"fields": "shares"})
        return data.get("shares", {}).get("count", 0)

    def get_comment_replies(self, comment_id: str) -> dict[str, Any]:
        return self._request("GET", f"{comment_id}/comments", {"fields": "id,message,from,created_time"})

    def get_post_permalink(self, post_id: str) -> dict[str, Any]:
        return self._request("GET", f"{post_id}", {"fields": "permalink_url"})

    def get_scheduled_posts(self) -> dict[str, Any]:
        return self._request("GET", f"{PAGE_ID}/scheduled_posts", {"fields": "id,message,scheduled_publish_time"})

    def get_page_info(self) -> dict[str, Any]:
        fields = "name,about,category,website,emails,phone,description,location"
        return self._request("GET", f"{PAGE_ID}", {"fields": fields})
