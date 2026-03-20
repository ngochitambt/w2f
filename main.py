from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl

from facebook_poster import FacebookPostError, post_to_group, post_to_page
from rewriter import RewriterError, rewrite_content
from scraper import ScraperError, scrape_article

app = FastAPI(title="W2F - Web to Facebook", description="Scrape articles, rewrite with AI, and post to Facebook")

# Serve static frontend
_static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=_static_dir), name="static")


# --- Request Models ---

class ScrapeRequest(BaseModel):
    url: HttpUrl


class RewriteRequest(BaseModel):
    title: str
    body: str


class PostToFacebookRequest(BaseModel):
    message: str
    link: str | None = None
    image_url: str | None = None
    target: str = "both"  # "page", "group", or "both"


class FullPipelineRequest(BaseModel):
    url: HttpUrl
    target: str = "both"


# --- Response Models ---

class ScrapeResponse(BaseModel):
    url: str
    title: str
    body: str
    images: list[str]


class RewriteResponse(BaseModel):
    title: str
    body: str


class FacebookPostResult(BaseModel):
    post_id: str
    target: str


class PostToFacebookResponse(BaseModel):
    results: list[FacebookPostResult]


class FullPipelineResponse(BaseModel):
    scraped: ScrapeResponse
    rewritten: RewriteResponse
    posted: PostToFacebookResponse


# --- Root Route ---

@app.get("/")
def index():
    """Serve the frontend."""
    return FileResponse(_static_dir / "index.html")


# --- Exception Handlers ---

@app.exception_handler(ScraperError)
async def scraper_error_handler(request, exc):
    return JSONResponse(status_code=422, content={"error": str(exc)})


@app.exception_handler(RewriterError)
async def rewriter_error_handler(request, exc):
    return JSONResponse(status_code=502, content={"error": str(exc)})


@app.exception_handler(FacebookPostError)
async def fb_error_handler(request, exc):
    return JSONResponse(status_code=502, content={"error": str(exc)})


# --- Endpoints ---

@app.post("/scrape", response_model=ScrapeResponse)
def api_scrape(req: ScrapeRequest):
    """Scrape article content from a URL."""
    result = scrape_article(str(req.url))
    return result


@app.post("/rewrite", response_model=RewriteResponse)
def api_rewrite(req: RewriteRequest):
    """Rewrite content using Claude AI."""
    result = rewrite_content(req.title, req.body)
    return result


@app.post("/post-to-facebook", response_model=PostToFacebookResponse)
def api_post_to_facebook(req: PostToFacebookRequest):
    """Post content to Facebook Page and/or Group."""
    results = []

    if req.target in ("page", "both"):
        result = post_to_page(req.message, req.link, req.image_url)
        results.append(result)

    if req.target in ("group", "both"):
        result = post_to_group(req.message, req.link)
        results.append(result)

    return {"results": results}


@app.post("/scrape-rewrite-post", response_model=FullPipelineResponse)
def api_full_pipeline(req: FullPipelineRequest):
    """Full pipeline: scrape article -> rewrite with AI -> post to Facebook."""
    # Step 1: Scrape
    scraped = scrape_article(str(req.url))

    # Step 2: Rewrite
    rewritten = rewrite_content(scraped["title"], scraped["body"])

    # Step 3: Post to Facebook
    message = f"{rewritten['title']}\n\n{rewritten['body']}"
    link = scraped["url"]
    image_url = scraped["images"][0] if scraped["images"] else None

    results = []
    if req.target in ("page", "both"):
        results.append(post_to_page(message, link, image_url))
    if req.target in ("group", "both"):
        results.append(post_to_group(message, link))

    return {
        "scraped": scraped,
        "rewritten": rewritten,
        "posted": {"results": results},
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
