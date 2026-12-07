

from web4ai.act.probe import probe
from web4ai.lifespan import CurrentPage


async def type_text(selector: str, text: str, page: CurrentPage) -> str:
    """
    Type text into an element.
    Args:
      selector: The selector found in aria_snapshot
    """
    el = await page.query_selector(selector)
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
