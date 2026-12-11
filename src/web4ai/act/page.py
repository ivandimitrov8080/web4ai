
from web4ai.lifespan import BrowserCtx, page


async def set_page(browser: BrowserCtx, url: str) -> list[str]:
    """
    Set the current active page that tools act on
    Args:
      url: The URL of the page
    Returns:
      A list of all the pages where the current page is marked with >
    """
    await page.set_page(browser, url)
    return await page.list_all_pages(browser)

async def list_pages(browser: BrowserCtx) -> list[str]:
    """
    Get a list of all pages
    Returns:
      A list of all the pages where the current page is marked with >
    """
    return await page.list_all_pages(browser)
