import html
import json
import re
from enum import Enum
from urllib.parse import parse_qs, unquote, urlencode, urljoin, urlparse

from crawl4ai import (
    CacheMode,
    CrawlerRunConfig,
    DefaultMarkdownGenerator,
    JsonCssExtractionStrategy,
    PruningContentFilterLXML,
)
from fastmcp import FastMCP
from toon import encode

from web4ai.lifespan import Crawler
from web4ai.util import rg

search_schema = {
    "name": "ddg-react",
    "baseSelector": "li[data-layout='organic'] article[data-testid='result']",
    "fields": [
        {"name": "title",   "selector": "[data-testid='result-title-a']", "type": "html"},
        {"name": "url",     "selector": "[data-testid='result-title-a']", "type": "attribute",
         "attribute": "href"},
        {"name": "display_url", "selector": "[data-testid='result-extras-url-link']", "type": "text"},
        {"name": "snippet", "selector": "[data-result='snippet']", "type": "html"},
        {"name": "sitelinks", "selector": "ul li[id^='sl-']", "type": "nested_list",
         "fields": [
             {"name": "label", "selector": "h3", "type": "text"},
             {"name": "url",   "selector": "a",  "type": "attribute", "attribute": "href"},
         ]},
    ],
}

def _text(s: str) -> str:
    if not s:
        return ""
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()

def _clean(href: str, base: str = "https://duckduckgo.com/") -> str:
    if not href:
        return ""
    href = href.strip()
    if href.startswith("//"):
        href = "https:" + href
    href = urljoin(base, href)          # handles /l/?... and /settings etc.
    u = urlparse(href)
    if u.path.startswith("/l/"):        # /l/?uddg=<encoded target>
        target = parse_qs(u.query).get("uddg", [""])[0]
        if target:
            return unquote(target)
    return href

def postprocess_search(raw: str, n: int = 10) -> str:
    out, seen_titles = [], set()
    for it in json.loads(raw or "[]"):
        u = _clean(it.get("url") or "")
        if not u.startswith("http") or "duckduckgo.com/y.js" in u:
            continue
        title = _text(it.get("title"))
        key = re.sub(r"\W+", "", title.lower())
        if not key or key in seen_titles:          # collapses mirror duplicates
            continue
        seen_titles.add(key)
        out.append({
            "title": title,
            "url": u,
            "snippet": _text(it.get("snippet")),
            "sitelinks": [{"label": _text(s.get("label")), "url": s.get("url")}
                          for s in (it.get("sitelinks") or [])],
        })
        if len(out) >= n:
            break
    return encode(out) if out else encode({"error": "no results parsed"})

search_config = CrawlerRunConfig(
    cache_mode=CacheMode.BYPASS,
    session_id="ddg",
    wait_for="css:li[data-layout='organic'] article[data-testid='result']",
    page_timeout=25_000,
    delay_before_return_html=0.4,
    extraction_strategy=JsonCssExtractionStrategy(search_schema),
    exclude_external_links=False,
    word_count_threshold=1,
    remove_overlay_elements=True,
)

fetch_config = CrawlerRunConfig(
    excluded_tags=["nav", "footer", "header", "aside", "form"],
    exclude_external_links=True,
    exclude_social_media_links=True,
    exclude_domains=["medium.com"],
    word_count_threshold=10,
    remove_overlay_elements=True,
    remove_consent_popups=True,
    cache_mode=CacheMode.ENABLED,
    markdown_generator=DefaultMarkdownGenerator(
        content_filter=PruningContentFilterLXML(
            threshold=0.45, threshold_type="dynamic", min_word_threshold=5)),
)

class DateFilter(str, Enum):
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
                 n: int = 10,
                 kl: str = "wt-wt",
                 df: DateFilter | None = None,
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
    params = {"q": query, "kl": kl, "kp": str(kp.value)}
    if df:
        params["df"] = df.value
    if page:
        params["s"] = str(page * 10)
    url = f"https://duckduckgo.com?{urlencode(params)}"
    r = await crawler.arun(
        url,
        config=search_config,
    )
    return postprocess_search(r.extracted_content, n=n)


async def fetch(url: str, crawler: Crawler, pattern: str = ".*", start = 1, end = 10_000_000) -> str:
    """Fetch a url and get the content with line numbers. Optionally use RipGrep to filter large output.
    Max 500 lines will be returned. Workflow is like so:
    If page is small and 500 lines are enough then it works.
    If 500 lines are not enough then:
    1. Filter for a match to get the line number
    2. Use the tool again to get a range of lines for the content without a regex pattern (default is .*)

    Args:
    url: The url to fetch.

    Optional args:
    pattern: A RipGrep regex pattern to use for filtering content. Default: .*
    start: The start line before filtering with a pattern. Default: 1
    end: The end line before filtering with a pattern. Default: 10_000_000
    """
    r = await crawler.arun(url, config=fetch_config)
    if r.markdown is not None:
        lines = r.markdown.splitlines()[start-1:end]
        return rg("\n".join(lines), pattern)
    else:
        return "Fetch returned no content."

def register_tools(mcp: FastMCP):
    mcp.tool(search)
    mcp.tool(fetch)
