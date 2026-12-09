from typing import Optional

from playwright.async_api import TimeoutError
from web4ai.act.validate import validate_locator
from web4ai.lifespan import CurrentPage

async def click(ref: str, page: CurrentPage, double_click: Optional[bool]) -> str:
    """
    Click an element.
    Args:
      ref: The ref found in see
      double: whether to double click (False)
    """
    el = page.get_by_ref(ref).first
    not_valid = await validate_locator(el)
    if not_valid:
        return not_valid
    try:
        if double_click:
            await el.dblclick()
        else:
            await el.click()
        return "ok"
    except TimeoutError as e:
        return f"{type(e)}: {e.message}"

async def hover(ref: str, page: CurrentPage) -> str:
    """
    Hover over an element.
    Args:
      ref: The ref found in see
    """
    el = page.get_by_ref(ref).first
    not_valid = await validate_locator(el)
    if not_valid:
        return not_valid
    try:
        await el.hover()
        return "ok"
    except TimeoutError as e:
        return f"{type(e)}: {e.message}"
