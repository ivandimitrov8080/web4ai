from patchright.async_api import BrowserContext, Page

pages: dict[str, Page] = {}

def _drop(page: Page) -> None:
    for key, p in list(pages.items()):
        if p is page:
            del pages[key]


async def page(browser: BrowserContext, id: str) -> Page:
    if id in pages:
        return pages[id]
    else:
        new_page = await browser.new_page()
        pages[id] = new_page
        new_page.on("close", _drop)
        new_page.set_default_timeout(30000)
        return pages[id]
