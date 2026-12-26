from contextlib import asynccontextmanager
from os.path import expanduser
from pathlib import Path
from shutil import which
from typing import Annotated

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, UndetectedAdapter
from crawl4ai.async_crawler_strategy import AsyncPlaywrightCrawlerStrategy
from fastmcp import Context
from fastmcp.dependencies import CurrentContext, Depends
from fastmcp.server.lifespan import lifespan
from patchright.async_api import (
    BrowserContext,
    Error,
    Page,
    Playwright,
    async_playwright,
)

from web4ai.lifespan.lock import lock
from web4ai.lifespan.page import get_page, new_page


async def _capture_aria(page: Page, *, config: CrawlerRunConfig, **_) -> Page:
    data = config.shared_data
    if not (data and data.get("aria_snapshot")):
        return page
    try:
        data["snapshot"] = await page.locator("body").aria_snapshot()
        return page
    except Error:
        data["snapshot"] = "Error getting aria snapshot."
        return page

HOME = Path.home()

agent_browser_dict: dict[str, BrowserContext] = {}

@lifespan
async def web_lifespan(_):
    pw = await async_playwright().start()
    context = await pw.chromium.launch(
        executable_path=which("chromium"),
        headless=False,
        chromium_sandbox=True,
    )

    browser_config = BrowserConfig(
        headless=True
    )
    strategy = AsyncPlaywrightCrawlerStrategy(
        browser_config=browser_config,
        browser_adapter=UndetectedAdapter(),
    )
    strategy.set_hook("before_return_html", _capture_aria)
    crawler = AsyncWebCrawler(crawler_strategy=strategy, config=browser_config)
    await crawler.start()

    try:
        yield {"pw": pw, "context": context, "crawler": crawler}
    finally:
        await crawler.close()
        await context.close()
        await pw.stop()

_current_context = CurrentContext()

def agent_id(ctx: Context = _current_context) -> str:
    req = ctx.request_context
    if req:
        meta = req.meta
        if not meta:
            raise RuntimeError
        key = "agent_id"
        if meta[key]:
            return meta[key]
        else:
            return "default"
    else:
        return "default"

async def get_browser_context(ctx: Context = _current_context) -> BrowserContext:
    id = agent_id(ctx)
    if id in agent_browser_dict:
        return agent_browser_dict[id]
    storage_dir =Path(expanduser(f"~/.local/share/web4ai/profile-patchright-{id}")) 
    storage_dir.mkdir(parents=True, exist_ok=True)
    state = storage_dir.joinpath("state.json")
    state.write_text("[]")
    c: BrowserContext = await ctx.lifespan_context["context"].new_context(storage_state=state)
    def drop(_: BrowserContext):
        agent_browser_dict.pop(id, None)
    c.on("close", drop)
    agent_browser_dict[id] = c
    return c

@asynccontextmanager
async def get_playwright(ctx: Context = _current_context):
    yield ctx.lifespan_context["pw"]

@asynccontextmanager
async def get_browser_ctx(ctx: Context = _current_context):
    async with lock(agent_id(ctx)):
        yield await get_browser_context(ctx)

@asynccontextmanager
async def get_crawler(ctx: Context = _current_context):
    yield ctx.lifespan_context["crawler"]

@asynccontextmanager
async def get_current_page(ctx: Context = _current_context):
    async with lock(agent_id(ctx)):
        browser: BrowserContext = await get_browser_context(ctx)
        page = await get_page(browser) or await new_page(browser)
        yield page

PW = Annotated[Playwright, Depends(get_playwright)]
BrowserCtx = Annotated[BrowserContext, Depends(get_browser_ctx)]
Crawler = Annotated[AsyncWebCrawler, Depends(get_crawler)]
CurrentPage = Annotated[Page, Depends(get_current_page)]
