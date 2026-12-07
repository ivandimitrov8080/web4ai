from web4ai.act.probe import probe
from web4ai.lifespan import CurrentPage


async def click(selector: str, page: CurrentPage) -> str:
    """
    Click an element.
    Args:
      selector: The selector found in see
    """
    el = await page.query_selector(selector)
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
        return "This click object has a href attribute. Use go(url) instead."
    await el.click()
    return "ok"
