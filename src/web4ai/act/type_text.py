from fastmcp import Context

from web4ai.act.page import page
from web4ai.act.probe import probe
from web4ai.lifespan import BrowserCtx


async def type_text(selector: str, text: str, browser: BrowserCtx, ctx: Context) -> str:
    """
    Type text into an element.
    Args:
      selector: The selector found in aria_snapshot
    """
    p = await page(browser, ctx)
    el = await p.query_selector(selector)
    if not el:
        return "Element not found on page."
    info = await probe(el)
    if info["file"]:
        return f"""{selector} is a file upload control, not a text field.
        Call attach(selector={selector!r}, file='<absolute path>') instead.
        """
    if not info["editable"]:
        return f"""{selector} is a <{info['tag']}> and is not editable, so nothing can be
        typed into it. Use see(type='fill') to get the real field, or attach()
        if you are trying to upload a file.
        """
    await el.fill(text)
    return "ok"
