from enum import Enum
from urllib.parse import urljoin

from fastmcp import Context, FastMCP

from web4ai.lifespan import BrowserCtx
from web4ai.util import get_project_root


class SeeMode(Enum):
    ARIA = "aria"
    ACTIONABLE = "actionable"

class SeeType(Enum):
    ALL = "all"
    CLICK = "click"
    SELECT = "select"
    FILL = "fill"
    TOGGLE = "toggle"
    NAGIVATE = "navigate"
    FILE = "file"

with open(f"{get_project_root()}/src/see.js", "r") as f:
    SEE = f.read()

_FILEC = """
e => {
  const T = n => (n.getAttribute('type') || '').toLowerCase();
  const isFileInput = n => !!n && n.tagName === 'INPUT' && T(n) === 'file';
  const forId = e.getAttribute('for');
  const byFor = forId ? document.getElementById(forId) : null;
  const file = isFileInput(e) ? e
    : isFileInput(byFor) ? byFor
    : e.querySelector('input[type=file]')
    || (e.nextElementSibling && e.nextElementSibling.matches('input[type=file]') ? e.nextElementSibling : null)
    || (e.closest('label') && e.closest('label').querySelector('input[type=file]')) || null;
  return {
    tag: e.tagName.toLowerCase(),
    role: e.getAttribute('role'),
    file: !!file,
    editable: e.matches('input, textarea, select') || e.isContentEditable,
  };
}
"""

async def _probe(el):
    return await el.evaluate(_FILEC)

def get_page(ctx: Context) -> int:
    req = ctx.request_context
    if req:
        meta = req.meta or {}
        return meta.get("page", 0)
    else:
        return 0

async def page(browser: BrowserCtx, ctx: Context):
    pages = [p for p in browser.pages if not p.is_closed()]
    idx = get_page(ctx)
    if idx < len(pages):
        return pages[idx]
    else:
        return await browser.new_page()

async def see(browser: BrowserCtx, ctx: Context, mode: SeeMode = SeeMode.ACTIONABLE, type: SeeType = SeeType.ALL) -> str:
    """
    Get the page contents depending on the mode.
    Args:
      mode:
        ACTIONABLE: return a structure representing all actionable elements with their css selectors.
        ARIA: return an aria snapshot of the page.
      type: The type of html elements to return
    """
    p = await page(browser, ctx)
    match mode:
        case SeeMode.ARIA:
            return await p.aria_snapshot()
        case SeeMode.ACTIONABLE:
            return await p.evaluate(SEE, type.value) or "No such type exists on this page."


async def go(url: str, browser: BrowserCtx, ctx: Context) -> str:
    """
    Visit a page in the browser.
    """
    p = await page(browser, ctx)
    await p.goto(url)
    return p.url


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
    info = await _probe(el)
    if info["file"]:
        return (f"{selector} opens a file chooser. Call attach(selector={selector!r}, "
                f"file='<absolute path>') instead of clicking it.")
    if info["editable"]:
        return (f"{selector} is a text field, not a button. Call type_text("
                f"selector={selector!r}, text=...) instead.")
    href = await el.get_attribute("href")
    if href:
        if href.lower().startswith("http"):
            return await go(urljoin(p.url, href), browser, ctx)
        else:
            return "This clickable element wants to open a href with a non-http scheme. Ignore."
    await el.click()
    return "ok"

async def attach(selector: str, file: str, browser: BrowserCtx, ctx: Context) -> str:
    """
    Attach a file.
    Args:
      selector: The selector found in see
      file: Absolute path to file to attach
    """
    p = await page(browser, ctx)
    el = await p.query_selector(selector)
    if not el:
        return "Element not found on page."
    target = await el.evaluate_handle("e => e.tagName === 'INPUT' && e.type === 'file' ? e :"
                                      " e.closest('label')?.querySelector('input[type=file]')"
                                      " || e.querySelector('input[type=file]') || null")
    handle = target.as_element()
    if handle is None:
        return (f"{selector} is not associated with a file input. Run see(type='file') "
                f"and pass that selector.")
    await handle.set_input_files(file)
    return "ok"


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
    info = await _probe(el)
    if info["file"]:
        return (f"{selector} is a file upload control, not a text field. Call "
                f"attach(selector={selector!r}, file='<absolute path>') instead.")
    if not info["editable"]:
        return (f"{selector} is a <{info['tag']}> and is not editable, so nothing can be "
                f"typed into it. Use see(type='fill') to get the real field, or attach() "
                f"if you are trying to upload a file.")
    await el.fill(text)
    return "ok"

    
def register_tools(mcp: FastMCP):
    mcp.tool(see)
    mcp.tool(go)
    mcp.tool(click)
    mcp.tool(type_text)
    mcp.tool(attach)

