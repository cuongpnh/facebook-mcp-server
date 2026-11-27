import os
from typing import Any
from facebook_api import FacebookAPI

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".tif", ".webp", ".heif"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # Facebook's photo upload limit
MAX_LOCAL_IMAGES = 10
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v"}
MAX_REEL_BYTES = 1024 * 1024 * 1024  # Reels upload limit (1 GB)


class Manager:
    def __init__(self):
        self.api = FacebookAPI()

    def post_to_facebook(self, message: str) -> dict[str, Any]:
        return self.api.post_message(message)

    def reply_to_comment(self, post_id: str, comment_id: str, message: str) -> dict[str, Any]:
        return self.api.reply_to_comment(comment_id, message)

    def comment_on_post(self, post_id: str, message: str) -> dict[str, Any]:
        return self.api.comment_on_post(post_id, message)

    def get_page_posts(self) -> dict[str, Any]:
        return self.api.get_posts()

    def get_post_comments(self, post_id: str) -> dict[str, Any]:
        return self.api.get_comments(post_id)

    def delete_post(self, post_id: str) -> dict[str, Any]:
        return self.api.delete_post(post_id)

    def delete_comment(self, comment_id: str) -> dict[str, Any]:
        return self.api.delete_comment(comment_id)

    def hide_comment(self, comment_id: str) -> dict[str, Any]:
        return self.api.hide_comment(comment_id)

    def unhide_comment(self, comment_id: str) -> dict[str, Any]:
        return self.api.unhide_comment(comment_id)

    def delete_comment_from_post(self, post_id: str, comment_id: str) -> dict[str, Any]:
        return self.api.delete_comment(comment_id)

    def filter_negative_comments(self, comments: dict[str, Any]) -> list[dict[str, Any]]:
        keywords = ["bad", "terrible", "awful", "hate", "dislike", "problem", "issue"]
        return [c for c in comments.get("data", []) if any(k in c.get("message", "").lower() for k in keywords)]

    def get_number_of_comments(self, post_id: str) -> int:
        # summary(true) gives the real total; the old version only counted the first page
        return self.api.get_comment_count(post_id)

    def get_number_of_likes(self, post_id: str) -> int:
        return self.api._request("GET", post_id, {"fields": "likes.summary(true)"}).get("likes", {}).get("summary", {}).get("total_count", 0)

    # --- Insights -----------------------------------------------------------
    # Meta deprecated post_impressions / post_impressions_unique (Graph API v25,
    # enforced for all versions from 2026-06-15) and removed post_engaged_users
    # earlier. Replacements: post_media_view (total views) and
    # post_total_media_view_unique (unique viewers). Not 1:1 with the old
    # impressions/reach numbers — different methodology.

    def get_post_insights(self, post_id: str) -> dict[str, Any]:
        metrics = [
            "post_media_view", "post_total_media_view_unique",
            "post_impressions_paid", "post_impressions_organic",
            "post_clicks", "post_reactions_by_type_total",
        ]
        return self.api.get_bulk_insights(post_id, metrics)

    def get_post_media_views(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_media_view")

    def get_post_unique_viewers(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_total_media_view_unique")

    # Old names kept so existing prompts/workflows don't break; they now map to
    # the replacement metrics.
    def get_post_impressions(self, post_id: str) -> dict[str, Any]:
        return self.get_post_media_views(post_id)

    def get_post_impressions_unique(self, post_id: str) -> dict[str, Any]:
        return self.get_post_unique_viewers(post_id)

    def get_post_impressions_paid(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_impressions_paid")

    def get_post_impressions_organic(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_impressions_organic")

    def get_post_clicks(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_clicks")

    def get_post_clicks_by_type(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_clicks_by_type")

    def check_token_status(self) -> dict[str, Any]:
        return self.api.debug_token()

    def get_post_reactions_like_total(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_reactions_like_total")

    def get_post_reactions_love_total(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_reactions_love_total")

    def get_post_reactions_wow_total(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_reactions_wow_total")

    def get_post_reactions_haha_total(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_reactions_haha_total")

    def get_post_reactions_sorry_total(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_reactions_sorry_total")

    def get_post_reactions_anger_total(self, post_id: str) -> dict[str, Any]:
        return self.api.get_insights(post_id, "post_reactions_anger_total")

    def get_post_top_commenters(self, post_id: str) -> list[dict[str, Any]]:
        comments = self.get_post_comments(post_id).get("data", [])
        counter = {}
        for comment in comments:
            user_id = comment.get("from", {}).get("id")
            if user_id:
                counter[user_id] = counter.get(user_id, 0) + 1
        return sorted([{"user_id": k, "count": v} for k, v in counter.items()], key=lambda x: x["count"], reverse=True)

    def post_image_to_facebook(self, image_url: str, caption: str) -> dict[str, Any]:
        return self.api.post_image_to_facebook(image_url, caption)

    def post_local_images(self, image_paths: list[str], message: str, publish_time: int = None) -> dict[str, Any]:
        """Upload local image files and publish (or schedule) one post with all of them.
        Nothing is posted unless every file uploads; already-uploaded photos are then removed."""
        if not image_paths:
            return {"error": {"message": "image_paths is empty."}}
        if len(image_paths) > MAX_LOCAL_IMAGES:
            return {"error": {"message": f"At most {MAX_LOCAL_IMAGES} images per post."}}
        paths = [os.path.abspath(os.path.expanduser(p)) for p in image_paths]
        for p in paths:
            if not os.path.isfile(p):
                return {"error": {"message": f"File not found: {p}"}}
            if os.path.splitext(p)[1].lower() not in IMAGE_EXTENSIONS:
                return {"error": {"message": f"Not a supported image type ({', '.join(sorted(IMAGE_EXTENSIONS))}): {p}"}}
            if os.path.getsize(p) > MAX_IMAGE_BYTES:
                return {"error": {"message": f"File is larger than {MAX_IMAGE_BYTES // (1024 * 1024)} MB: {p}"}}

        media_ids: list[str] = []
        for p in paths:
            res = self.api.upload_unpublished_photo(p, temporary=publish_time is not None)
            if "id" not in res:
                for mid in media_ids:
                    self.api.delete_post(mid)
                return {"error": {"message": f"Upload failed for {p}", "detail": res.get("error", res)}}
            media_ids.append(res["id"])

        result = self.api.post_with_media(message, media_ids, publish_time)
        if "id" not in result:
            for mid in media_ids:
                self.api.delete_post(mid)
        return result

    def post_local_reel(self, video_path: str, description: str, publish_time: int = None) -> dict[str, Any]:
        """Upload a local vertical video and publish (or schedule) it as a Page Reel."""
        path = os.path.abspath(os.path.expanduser(video_path))
        if not os.path.isfile(path):
            return {"error": {"message": f"File not found: {path}"}}
        if os.path.splitext(path)[1].lower() not in VIDEO_EXTENSIONS:
            return {"error": {"message": f"Not a supported video type ({', '.join(sorted(VIDEO_EXTENSIONS))}): {path}"}}
        if os.path.getsize(path) > MAX_REEL_BYTES:
            return {"error": {"message": f"File is larger than 1 GB: {path}"}}

        start = self.api.start_reel_upload()
        video_id = start.get("video_id")
        if not video_id:
            return {"error": {"message": "Could not start Reel upload", "detail": start.get("error", start)}}
        upload = self.api.upload_reel_file(video_id, path)
        if not upload.get("success"):
            return {"error": {"message": "Video upload failed", "video_id": video_id, "detail": upload.get("error", upload)}}
        result = self.api.finish_reel_upload(video_id, description, publish_time)
        if not result.get("success"):
            return {"error": {"message": "Could not publish Reel", "video_id": video_id, "detail": result.get("error", result)}}
        return {"success": True, "video_id": video_id, "scheduled_publish_time": publish_time,
                "note": "Meta processes the video for a few minutes; check with get_reel_status."}

    def get_reel_status(self, video_id: str) -> dict[str, Any]:
        return self.api.get_video_status(video_id)

    def send_dm_to_user(self, user_id: str, message: str) -> dict[str, Any]:
        return self.api.send_dm_to_user(user_id, message)
    
    def update_post(self, post_id: str, new_message: str) -> dict[str, Any]:
        return self.api.update_post(post_id, new_message)

    def schedule_post(self, message: str, publish_time: int) -> dict[str, Any]:
        return self.api.schedule_post(message, publish_time)

    def get_page_fan_count(self) -> int:
        return self.api.get_page_fan_count()

    def get_post_share_count(self, post_id: str) -> int:
        return self.api.get_post_share_count(post_id)

    def get_post_reactions_breakdown(self, post_id: str) -> dict[str, Any]:
        """Return counts for all reaction types on a post."""
        # One metric returns every reaction type, e.g. {"like": 10, "love": 3, ...}
        raw = self.api.get_insights(post_id, "post_reactions_by_type_total")
        if "error" in raw:
            return raw
        for item in raw.get("data", []):
            if item.get("name") == "post_reactions_by_type_total":
                return item.get("values", [{}])[0].get("value") or {}
        return {}

    def bulk_delete_comments(self, comment_ids: list[str]) -> list[dict[str, Any]]:
        """Delete multiple comments and return their results."""
        results = []
        for cid in comment_ids:
            res = self.api.delete_comment(cid)
            results.append({"comment_id": cid, "result": res})
        return results

    def bulk_hide_comments(self, comment_ids: list[str]) -> list[dict[str, Any]]:
        """Hide multiple comments and return their results."""
        results = []
        for cid in comment_ids:
            res = self.api.hide_comment(cid)
            results.append({"comment_id": cid, "result": res})
        return results

    def bulk_unhide_comments(self, comment_ids: list[str]) -> list[dict[str, Any]]:
        """Unhide multiple comments and return their results."""
        results = []
        for cid in comment_ids:
            res = self.api.unhide_comment(cid)
            results.append({"comment_id": cid, "result": res})
        return results

    def get_comment_replies(self, comment_id: str) -> dict[str, Any]:
        return self.api.get_comment_replies(comment_id)

    def get_post_permalink(self, post_id: str) -> dict[str, Any]:
        return self.api.get_post_permalink(post_id)

    def get_scheduled_posts(self) -> dict[str, Any]:
        return self.api.get_scheduled_posts()

    def get_page_info(self) -> dict[str, Any]:
        return self.api.get_page_info()
