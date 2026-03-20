from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


class ScraperError(Exception):
    pass


_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

_SKIP_IMAGE_KEYWORDS = {"pixel", "tracking", "1x1", "spacer", "blank", "logo"}


def _extract_title(soup: BeautifulSoup) -> str:
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        return og_title["content"].strip()

    h1 = soup.find("h1")
    if h1:
        return h1.get_text(strip=True)

    title_tag = soup.find("title")
    if title_tag:
        return title_tag.get_text(strip=True)

    return ""


def _find_content_container(soup: BeautifulSoup):
    article = soup.find("article")
    if article:
        return article

    # Fallback: find the div with the most <p> tags
    best = None
    best_count = 0
    for div in soup.find_all("div"):
        p_count = len(div.find_all("p", recursive=True))
        if p_count > best_count:
            best_count = p_count
            best = div

    return best or soup.body or soup


def _extract_body(container) -> str:
    paragraphs = []
    for p in container.find_all("p"):
        text = p.get_text(strip=True)
        if len(text) >= 20:
            paragraphs.append(text)

    return "\n\n".join(paragraphs)


def _extract_images(container, base_url: str) -> list[str]:
    images = []
    for img in container.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if not src or src.startswith("data:"):
            continue

        src_lower = src.lower()
        if any(kw in src_lower for kw in _SKIP_IMAGE_KEYWORDS):
            continue

        # Skip tiny images
        width = img.get("width")
        height = img.get("height")
        try:
            if width and int(width) < 100:
                continue
            if height and int(height) < 100:
                continue
        except ValueError:
            pass

        absolute_url = urljoin(base_url, src)
        if absolute_url not in images:
            images.append(absolute_url)

    return images


def scrape_article(url: str) -> dict:
    """Scrape an article from the given URL.

    Returns:
        dict with keys: url, title, body, images
    """
    try:
        response = requests.get(url, headers=_HEADERS, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        raise ScraperError(f"Failed to fetch URL: {e}") from e

    soup = BeautifulSoup(response.text, "html.parser")

    title = _extract_title(soup)
    container = _find_content_container(soup)
    body = _extract_body(container)
    images = _extract_images(container, url)

    if not title and not body:
        raise ScraperError("Could not extract content from URL")

    return {
        "url": url,
        "title": title,
        "body": body,
        "images": images,
    }
