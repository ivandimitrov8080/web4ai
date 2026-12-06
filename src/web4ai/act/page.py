from fastmcp import Context

from web4ai.lifespan import BrowserCtx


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
