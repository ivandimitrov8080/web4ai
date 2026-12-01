from crawl4ai import (
    CacheMode,
    CrawlerRunConfig,
    DefaultMarkdownGenerator,
    JsonCssExtractionStrategy,
    PruningContentFilterLXML,
)
from fastmcp import FastMCP

from web4ai.lifespan import Crawler
from web4ai.util import rg

search_schema = {
    "name": "ddg-react",
    "baseSelector": "li[data-layout='organic'] article[data-testid='result']",
    "fields": [
        {"name": "title",   "selector": "[data-testid='result-title-a']", "type": "text"},
        {"name": "url",     "selector": "[data-testid='result-title-a']", "type": "attribute",
         "attribute": "href"},
        {"name": "display_url", "selector": "[data-testid='result-extras-url-link']", "type": "text"},
        {"name": "snippet", "selector": "[data-result='snippet']", "type": "text"},
        {"name": "sitelinks", "selector": "ul li[id^='sl-']", "type": "nested_list",
         "fields": [
             {"name": "label", "selector": "h3", "type": "text"},
             {"name": "url",   "selector": "a",  "type": "attribute", "attribute": "href"},
         ]},
    ],
}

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

async def search(query: str, crawler: Crawler) -> str:
    """Search the web for query.
    Args:
    query: The search terms to look up.
    """
    r = await crawler.arun(
        f"https://duckduckgo.com?q={query}",
        data={"q": query},
        config=search_config,
    )
    return r.extracted_content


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
