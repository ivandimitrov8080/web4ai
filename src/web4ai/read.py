import asyncio
import json
from enum import Enum
from urllib.parse import parse_qs, unquote, urlencode, urljoin, urlparse

from crawl4ai import (
    CacheMode,
    CrawlerRunConfig,
    DefaultMarkdownGenerator,
    JsonCssExtractionStrategy,
)
from fastmcp import FastMCP
from toon import encode

from web4ai.lifespan import Crawler
from web4ai.util import rg

search_lock = asyncio.Lock()
fetch_lock = asyncio.Lock()

search_schema = {
    "name": "ddg-lite",
    "baseSelector": "tr:has(a.result-link)",
    "fields": [
        {
            "name": "url",
            "selector": "a.result-link",
            "type": "attribute", "attribute": "href"
        },
        {
            "name": "title",
            "selector": "a.result-link",
            "type": "text"
        },
        {
            "name": "snippet",
            "source": "+ tr",
            "selector": "td.result-snippet",
            "type": "text",
            "default": None
        },
    ],
}

def _clean(href: str, base: str = "https://duckduckgo.com/") -> str:
    if not href:
        return ""
    href = href.strip()
    if href.startswith("//"):
        href = "https:" + href
    href = urljoin(base, href)
    u = urlparse(href)
    if u.path.startswith("/l/"):
        target = parse_qs(u.query).get("uddg", [""])[0]
        if target:
            return unquote(target)
    return href

def postprocess_search(raw: str) -> str:
    out = []
    l = json.loads(raw) or []
    for i in l:
        i["url"] = _clean(i["url"])
        out.append(i)
    return encode(out) if out else encode({"error": "no results parsed"})

search_config = CrawlerRunConfig(
    cache_mode=CacheMode.BYPASS,
    page_timeout=10_000,
    extraction_strategy=JsonCssExtractionStrategy(search_schema),
    word_count_threshold=1,
)

fetch_config = CrawlerRunConfig(
    remove_overlay_elements=True,
    remove_consent_popups=True,
    cache_mode=CacheMode.BYPASS,
    markdown_generator=DefaultMarkdownGenerator(),
)

class DateFilter(str, Enum):
    NONE = ""
    DAY = "d"
    WEEK = "w"
    MONTH = "m"
    YEAR = "y"

class SafeSearch(int, Enum):
    OFF = -2
    MODERATE = -1
    STRICT = 1

async def search(query: str,
                 crawler: Crawler,
                 kl: str = "wt-wt",
                 df: DateFilter = DateFilter.NONE,
                 page: int = 0,
                 kp: SafeSearch = SafeSearch.OFF) -> str:
    """Search the web for query.
    Args:
      query: The search terms to look up.
      n: Limit the number of results returned (max 10)
      kl: The duckduckgo region to search in.
      df: The date filter - query results published in this window.
      page: The results page to query.
      kp: Save search (-2 off, -1 moderate, 1 strict)
    """
    async with search_lock:
        params = {"q": query, "kl": kl, "kp": str(kp.value)}
        if df:
            params["df"] = df.value
        if page:
            params["s"] = str(page * 10)
        url = f"https://lite.duckduckgo.com/lite?{urlencode(params)}"
        r = await crawler.arun(
            url,
            config=search_config,
        )
        return postprocess_search(r.extracted_content)


async def fetch(url: str,
                crawler: Crawler,
                pattern: str = ".*",
                start = 1,
                end = 10_000_000) -> str:
    """Fetch a url and get the content with line numbers. Optionally use RipGrep to filter large output.
    Max 500 lines will be returned. Workflow is like so:
    If page is small and 500 lines are enough then it works.
    If 500 lines are not enough then:
    1. Filter for a match to get the line number
    2. Use the tool again to get a range of lines for the content without a regex pattern

    Args:
    url: The url to fetch.

    Optional args:
    pattern: A RipGrep regex pattern to use for filtering content.
    start: The start line before filtering with a pattern.
    end: The end line before filtering with a pattern.
    """
    async with fetch_lock:
        r = await crawler.arun(url, config=fetch_config)
        if r.markdown:
            return rg("\n".join(r.markdown.splitlines()[start-1:end]), pattern)
        else:
            return "Fetch returned no content."

async def aria_snapshot_read(url: str, crawler: Crawler) -> str:
    """Fetch a url and get the aria_snapshot of the page.

    Args:
    url: The url to get the aria_snapshot of.
    """
    async with fetch_lock:
        shared_data = {"aria_snapshot": True, "snapshot": "No content."}
        await crawler.arun(url, config=fetch_config.clone(shared_data=shared_data))
        return shared_data["snapshot"]

def register_tools(mcp: FastMCP):
    mcp.tool(search)
    mcp.tool(fetch)
    mcp.tool(aria_snapshot_read)
