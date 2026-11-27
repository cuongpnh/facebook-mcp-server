# Facebook MCP Server

This project is a **MCP server** for automating and managing interactions on a Facebook Page using the Facebook Graph API. It exposes tools to create posts, moderate comments, fetch post insights, and filter negative feedback — ready to plug into Claude, or other LLM-based agents.

[![Trust Score](https://archestra.ai/mcp-catalog/api/badge/quality/HagaiHen/facebook-mcp-server)](https://archestra.ai/mcp-catalog/hagaihen__facebook-mcp-server)
<a href="https://glama.ai/mcp/servers/@HagaiHen/facebook-mcp-server">
  <img width="380" height="200" src="https://glama.ai/mcp/servers/@HagaiHen/facebook-mcp-server/badge" />
</a>

---

## 🤖 What Is This?

This MCP provides a suite of AI-callable tools that connect directly to a Facebook Page, abstracting common API operations as LLM-friendly functions.

### ✅ Benefits

- Empowers **social media managers** to automate moderation and analytics.
- Seamlessly integrates with **Claude Desktop or any Agent client**.
- Enables fine-grained control over Facebook content from natural language.

---

## 📦 Features

| Tool                             | Description                                                         |
|----------------------------------|---------------------------------------------------------------------|
| `post_to_facebook`               | Create a new Facebook post with a message.                          |
| `reply_to_comment`               | Reply to a specific comment on a post.                              |
| `comment_on_post`                | Add a top-level comment as the Page (e.g. link in first comment).   |
| `get_page_posts`                 | Retrieve recent posts from the Page.                                |
| `get_post_comments`              | Fetch comments on a given post.                                     |
| `delete_post`                    | Delete a specific post by ID.                                       |
| `delete_comment`                 | Delete a specific comment by ID.                                    |
| `hide_comment`                   | Hide a comment from public view.                         |
| `unhide_comment`                 | Unhide a previously hidden comment.                      |
| `delete_comment_from_post`       | Alias for deleting a comment from a specific post.                  |
| `filter_negative_comments`       | Filter out comments with negative sentiment keywords.               |
| `get_number_of_comments`         | Count the number of comments on a post.                             |
| `get_number_of_likes`            | Count the number of likes on a post.                                |
| `get_post_media_views` | Get total media views (replaces deprecated `post_impressions`). |
| `get_post_unique_viewers` | Get unique viewers (replaces deprecated `post_impressions_unique`). |
| `get_post_impressions` | Legacy alias → `get_post_media_views`. |
| `get_post_impressions_unique` | Legacy alias → `get_post_unique_viewers`. |
| `get_post_impressions_paid`      | Get number of paid impressions on the post.                         |
| `get_post_impressions_organic`   | Get number of organic impressions on the post.                      |
| `get_post_clicks_by_type` | Clicks broken down by type (replaces removed `post_engaged_users`). |
| `get_post_clicks`                | Get number of clicks on the post.                                   |
| `get_post_reactions_like_total`  | Get total number of 'Like' reactions.                               |
| `get_post_top_commenters`        | Get the top commenters on a post.                                   |
| `post_image_to_facebook`         | Post an image with a caption to the Facebook page.                  |
| `post_local_images_to_facebook`  | Post up to 10 images from local files in one post, now or scheduled. |
| `post_local_reel`                | Post a local vertical video (9:16, 3-90s) as a Page Reel, now or scheduled. |
| `get_reel_status`                | Check a Reel's processing/publishing status and permalink.           |
| `send_dm_to_user`                | Send a direct message to a user.                                    |
| `update_post`                    | Updates an existing post's message.                                 |
| `schedule_post`                  | Schedule a post for future publication.                     |
| `get_page_fan_count`             | Retrieve the total number of Page fans.                     |
| `get_post_share_count`           | Get the number of shares on a post.                         |
| `get_post_reactions_breakdown`   | Get all reaction counts for a post in one call.              |
| `bulk_delete_comments`           | Delete multiple comments by ID.                              |
| `bulk_hide_comments`             | Hide multiple comments by ID.                               |
| `bulk_unhide_comments`           | Unhide multiple comments by ID.                             |
| `get_comment_replies`            | Get all replies to a specific comment.                      |
| `get_post_permalink`             | Get the permalink URL of a post.                            |
| `get_scheduled_posts`            | List all scheduled (unpublished) posts on the Page.         |
| `get_page_info` | Get extended Page details (name, about, category, website). |
| `check_token_status` | Check whether the Page token is valid, its expiry and scopes. |

---

## 🚀 Setup & Installation

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/facebook-mcp-server.git
cd facebook-mcp-server
```

### 2. 🛠️ Installation

Install dependencies using uv, a fast Python package manager:
If uv is not already installed, run:
```bash
curl -Ls https://astral.sh/uv/install.sh | bash
```

Once uv is installed, install the project dependencies:
```bash
uv pip install -r requirements.txt
```

### 3. Set Up Environment

Create a .env file in the root directory and add your Facebook Page credentials. 
You can obtain these from  https://developers.facebook.com/tools/explorer

```bash
FACEBOOK_ACCESS_TOKEN=your_facebook_page_access_token
FACEBOOK_PAGE_ID=your_page_id
# optional, for check_token_status and refresh_token.py
FACEBOOK_APP_ID=your_app_id
FACEBOOK_APP_SECRET=your_app_secret
```

### 4. Get a Page token that doesn't expire (recommended)

Tokens copied straight from Graph API Explorer expire within hours. Run once:

```
python refresh_token.py <short_lived_user_token>
```

It exchanges your token for a long-lived one, fetches the Page token (which has no expiry) and writes it to `.env`. See the docstring in `refresh_token.py` for the permissions to tick.

## 🧩 Using with Claude Desktop
To set up the FacebookMCP in Clade:

1.	Open Clade.
2.	Go to Settings → Developer → Edit Config.
3.	In the config file that opens, add the following entry:

```bash
"FacebookMCP": {
  "command": "uv",
  "args": [
    "run",
    "--with", "mcp",
    "--with", "requests",
    "--with", "python-dotenv",
    "--directory", "/path/to/facebook-mcp-server",
    "python", "server.py"
  ]",
    "--with",
    "requests",
    "mcp",
    "run",
    "/path/to/facebook-mcp-server/server.py"
  ]
}
```

---

## ✅ You’re Ready to Go!

That’s it — your Facebook MCP server is now fully configured and ready to power Claude Desktop. You can now post, moderate, and measure engagement all through natural language prompts!

---

## 📝 Changes in this fork (Oct 2026)

- **Graph API v22.0 → v25.0** (override with `FACEBOOK_GRAPH_API_VERSION`).
- **Insights fixed for Meta's June 15, 2026 deprecation:** `post_impressions` → `post_media_view`, `post_impressions_unique` → `post_total_media_view_unique`. The new numbers use a different methodology, so they won't match old impressions/reach 1:1.
- Removed `get_post_engaged_users` (metric no longer exists); use `get_post_clicks_by_type` instead.
- `get_post_insights` no longer fails entirely when one metric is rejected; bad metrics are listed under `errors`.
- `get_post_reactions_breakdown` uses the single `post_reactions_by_type_total` metric.
- `get_number_of_comments` now returns the real total instead of only the first page.
- Works with **mcp 2.x** (where `FastMCP` was renamed) as well as 1.x; runs directly with `python server.py`.
- Clearer errors: expired token, missing permissions and rate limits come back with a `hint`; requests have a timeout.
- New `refresh_token.py` script and `check_token_status` tool.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!  
Feel free to fork the repo and submit a pull request.

- Create a branch: `git checkout -b feature/YourFeature`
- Commit your changes: `git commit -m 'feat: add new feature'`
- Push to the branch: `git push origin feature/YourFeature`
- Open a pull request 🎉
