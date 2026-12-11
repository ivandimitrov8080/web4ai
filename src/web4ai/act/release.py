from web4ai.lifespan import BrowserCtx


async def release(browser: BrowserCtx):
    await browser.close()
    return "ok"
