from web4ai.lifespan import CurrentPage


async def release(page: CurrentPage):
    await page.close()
    return "ok"
