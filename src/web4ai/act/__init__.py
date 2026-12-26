import asyncio
import functools
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from fastmcp import FastMCP
from patchright.async_api import Error, TimeoutError

from web4ai.lifespan import BrowserCtx, CurrentPage, page

WEB_SCHEMES = {"http", "https"}
CHALLENGE_MARKERS = ("Checking your browser", "Just a moment", "cf-browser-verification")

def resolve(base: str, href: str) -> str | None:
    h = (href or "").strip()
    if not h or h.startswith("#"):
        return None
    absu = urljoin(base or "", h)
    if urlsplit(absu).scheme.lower() not in WEB_SCHEMES:
        return None
    return absu

async def goto(url: str, page: CurrentPage) -> str:
    """
    Visit a URL in the current browser page.
    Args:
      url: Absolute or relative URL.
    Return:
      The aria_snapshot of the page after navigating.
    """
    target = resolve(page.url or "", url)
    if target is None:
        return f"Scheme not supported or no-op: {url}"
    response = await page.goto(target)
    body = str(await response.body()) if response else ""
    if any(m in body for m in CHALLENGE_MARKERS):
        await asyncio.sleep(10)
    if response and response.status not in range(200, 300):
        return f"Error: {response.status_text}, {await response.body()}"
    return await page.aria_snapshot(mode="ai")

async def aria_snapshot_act(page: CurrentPage, depth: int | None = None, boxes: bool | None = None) -> str:
    """
    Current page contents with refs for each element.
    Args:
        boxes : Union[bool, None]
            When `true`, appends each element's bounding box as `[box=x,y,width,height]` to the snapshot. Coordinates are
            relative to the viewport, in CSS pixels, as returned by
            [`Element.getBoundingClientRect()`](https://developer.mozilla.org/en-US/docs/Web/API/Element/getBoundingClientRect).
            Defaults to `false`.
        depth : Union[int, None]
            When specified, limits the depth of the snapshot.
    Return:
      The current page contents.
    """
    return await page.aria_snapshot(mode='ai', depth=depth, boxes=boxes)

async def click(ref: str, page: CurrentPage, double_click: bool | None) -> str:
    """
    Click an element.
    Args:
      ref: The ref found in see
      double: whether to double click (False)
    """
    el = page.get_by_ref(ref).first
    if double_click:
        await el.dblclick()
    else:
        await el.click()
    return "ok"

async def hover(ref: str, page: CurrentPage) -> str:
    """
    Hover over an element.
    Args:
      ref: The ref found in see
    """
    el = page.get_by_ref(ref).first
    await el.hover()
    return "ok"

async def type_text(ref: str, text: str, page: CurrentPage) -> str:
    """
    Type text into an element.
    Args:
      ref: The ref found in aria_snapshot
    """
    text = text.strip()
    el = page.get_by_ref(ref).first
    await el.press_sequentially(text, timeout=2000)
    return "ok"

async def attach(ref: str, files: list[str], page: CurrentPage) -> str:
    """
    Attach one or multiple files.
    Args:
      ref: The ref found in see
    """
    invalid = list(filter(lambda f: not Path(f).exists(), files))
    if invalid:
        return f"The following files were not found on disk {invalid}"
    el = page.get_by_ref(ref).first
    async with page.expect_file_chooser() as fc:
        await el.click()
        chooser = await fc.value
        await chooser.set_files(files)
    return "ok"



async def select_option(ref: str, options: list[str], page: CurrentPage) -> str:
    """
    Select an option or multiple on an element.
    Args:
      ref: The ref found in see.
      options: The options to select.
    """
    el = page.get_by_ref(ref).first
    return str(await el.select_option(options, timeout=2000))

async def set_checked(ref: str, checked: bool, page: CurrentPage) -> str:
    """
    Check or uncheck a checkbox.
    Args:
      ref: The ref found in see.
      checked: Set the checked val.
    """
    el = page.get_by_ref(ref).first
    await el.set_checked(checked, timeout=2000)
    return "ok"

async def set_current_page(browser: BrowserCtx, url: str) -> list[str]:
    """
    Set the current active page that tools act on
    Args:
      url: The URL of the page
    Returns:
      A list of all the pages where the current page is marked with >
    """
    await page.set_page(browser, url)
    return await page.list_all_pages(browser)

async def list_all_pages(browser: BrowserCtx) -> list[str]:
    """
    Get a list of all pages
    Returns:
      A list of all the pages where the current page is marked with >
    """
    return await page.list_all_pages(browser)

async def release(browser: BrowserCtx):
    await browser.close()
    return "ok"

def safe(fn):
    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        try:
            return await fn(*args, **kwargs)
        except TimeoutError as e:
            return f"TimeoutError: {e.message}"
        except Error as e:
            return f"{e.name or type(e).__name__}: {e.message}"
    return wrapper

def register_tools(mcp: FastMCP):
    tools = [aria_snapshot_act,
             goto,
             click,
             hover,
             type_text,
             attach,
             release,
             select_option,
             set_checked,
             set_current_page,
             list_all_pages]
    for t in tools:
        mcp.tool(safe(t))
