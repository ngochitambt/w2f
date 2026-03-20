import requests

import config


class FacebookPostError(Exception):
    pass


FB_GRAPH_URL = "https://graph.facebook.com/v19.0"


def _check_response(resp: requests.Response) -> dict:
    data = resp.json()
    if "error" in data:
        msg = data["error"].get("message", "Unknown Facebook API error")
        raise FacebookPostError(f"Facebook API error: {msg}")
    return data


def post_to_page(
    message: str,
    link: str | None = None,
    image_url: str | None = None,
) -> dict:
    """Post content to a Facebook Page.

    Returns:
        dict with keys: post_id, target
    """
    if not config.FB_PAGE_ACCESS_TOKEN or not config.FB_PAGE_ID:
        raise FacebookPostError("FB_PAGE_ACCESS_TOKEN and FB_PAGE_ID are required")

    try:
        if image_url:
            # Post as photo with caption
            url = f"{FB_GRAPH_URL}/{config.FB_PAGE_ID}/photos"
            payload = {
                "access_token": config.FB_PAGE_ACCESS_TOKEN,
                "caption": message,
                "url": image_url,
            }
        else:
            # Post as text (with optional link)
            url = f"{FB_GRAPH_URL}/{config.FB_PAGE_ID}/feed"
            payload = {
                "access_token": config.FB_PAGE_ACCESS_TOKEN,
                "message": message,
            }
            if link:
                payload["link"] = link

        resp = requests.post(url, data=payload, timeout=30)
        data = _check_response(resp)

        return {
            "post_id": data.get("id", data.get("post_id", "")),
            "target": "page",
        }
    except requests.RequestException as e:
        raise FacebookPostError(f"Network error posting to page: {e}") from e


def post_to_group(
    message: str,
    link: str | None = None,
) -> dict:
    """Post content to a Facebook Group.

    Returns:
        dict with keys: post_id, target
    """
    if not config.FB_PAGE_ACCESS_TOKEN or not config.FB_GROUP_ID:
        raise FacebookPostError("FB_PAGE_ACCESS_TOKEN and FB_GROUP_ID are required")

    try:
        url = f"{FB_GRAPH_URL}/{config.FB_GROUP_ID}/feed"
        payload = {
            "access_token": config.FB_PAGE_ACCESS_TOKEN,
            "message": message,
        }
        if link:
            payload["link"] = link

        resp = requests.post(url, data=payload, timeout=30)
        data = _check_response(resp)

        return {
            "post_id": data.get("id", data.get("post_id", "")),
            "target": "group",
        }
    except requests.RequestException as e:
        raise FacebookPostError(f"Network error posting to group: {e}") from e
