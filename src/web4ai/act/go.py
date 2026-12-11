from urllib.parse import urljoin, urlsplit

from patchright.async_api import TimeoutError

from web4ai.lifespan import CurrentPage

WEB_SCHEMES = {"http", "https"}

def resolve(base: str, href: str) -> str | None:
    h = (href or "").strip()
    if not h or h.startswith("#"):
        return None
    absu = urljoin(base or "", h)
    if urlsplit(absu).scheme.lower() not in WEB_SCHEMES:
        return None
    return absu

async def go(url: str, page: CurrentPage) -> str:
    """
    Visit a URL in the current browser page.
    Args:
      url: Absolute or relative URL.
    """
    target = resolve(page.url or "", url)
    if target is None:
        return f"Scheme not supported or no-op: {url}"
    try:
        await page.goto(target)
    except TimeoutError as e:
        return f"{type(e)}: {e.message}"
    return await page.aria_snapshot(mode="ai")
