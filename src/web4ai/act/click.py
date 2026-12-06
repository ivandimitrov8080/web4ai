
from fastmcp import Context

from web4ai.act.go import go
from web4ai.act.page import page
from web4ai.act.probe import probe
from web4ai.lifespan import BrowserCtx


async def click(selector: str, browser: BrowserCtx, ctx: Context) -> str:
    """
    Click an element.
    Args:
      selector: The selector found in see
    """
    p = await page(browser, ctx)
    el = await p.query_selector(selector)
    if not el:
        return "Element not found on page."
    info = await probe(el)
    if info["file"]:
        return f"""{selector} opens a file chooser. Call attach(selector={selector!r},
        file='<absolute path>') instead of clicking it.
        """
    if info["editable"]:
        return f"""{selector} is a text field, not a button. Call type_text(
        selector={selector!r}, text=...) instead.
        """
    href = await el.get_attribute("href")
    if href:
        return await go(href, browser, ctx)
    await el.click()
    return "ok"
