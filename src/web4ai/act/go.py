from urllib.parse import urljoin, urlsplit

from fastmcp import Context

from web4ai.act.page import page
from web4ai.lifespan import BrowserCtx

WEB_SCHEMES = {"http", "https"}

def resolve(base: str, href: str) -> str | None:
    h = (href or "").strip()
    if not h or h.startswith("#"):
        return None
    absu = urljoin(base or "", h)
    if urlsplit(absu).scheme.lower() not in WEB_SCHEMES:
        return None
    return absu

async def go(url: str, browser: BrowserCtx, ctx: Context) -> str:
    """
    Visit a URL in the current browser page.
    Args:
      url: Absolute or relative URL.
    """
    p = await page(browser, ctx)
    target = resolve(p.url, url)
    if target is None:
        return f"Scheme not supported or no-op: {url}"
    try:
        await p.goto(target)
    except TimeoutError as e:
        return f"Navigation failed: {url} ({type(e).__name__})"
    return p.url
