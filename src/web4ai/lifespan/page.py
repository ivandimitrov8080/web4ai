from types import FunctionType

from patchright.async_api import BrowserContext, Page

current_pages: dict[BrowserContext, Page] = {}

def _drop(browser: BrowserContext) -> FunctionType:
    def f(_: Page):
        del current_pages[browser]
    return f

async def new_page(browser: BrowserContext) -> Page:
    page = await browser.new_page()
    page.on("close", _drop(browser))
    current_pages[browser] = page
    return page

async def get_page(browser: BrowserContext) -> Page | None:
    return current_pages.get(browser, None)

async def set_page(browser: BrowserContext, url: str) -> Page | None:
    pages = list(filter(lambda p: p.url == url, browser.pages))
    if len(pages) > 0:
        current_pages[browser] = pages[0]
        return pages[0]

async def list_all_pages(browser: BrowserContext) -> list[str]:
    res = []
    cp = current_pages[browser]
    for p in browser.pages:
            res.append(f">{p.url}" if p.url == cp.url else p.url)
    return res
