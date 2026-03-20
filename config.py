import os

from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY: str = os.environ.get("ANTHROPIC_API_KEY", "")
FB_PAGE_ACCESS_TOKEN: str = os.environ.get("FB_PAGE_ACCESS_TOKEN", "")
FB_PAGE_ID: str = os.environ.get("FB_PAGE_ID", "")
FB_GROUP_ID: str = os.environ.get("FB_GROUP_ID", "")
