from playwright.async_api import TimeoutError

from web4ai.act.validate import validate_locator
from web4ai.lifespan import CurrentPage


async def select(ref: str, options: list[str], page: CurrentPage) -> str:
    """
    Select an option or multiple on an element.
    Args:
      ref: The ref found in see.
      options: The options to select.
    """
    el = page.get_by_ref(ref).first
    not_valid = await validate_locator(el)
    if not_valid:
        return not_valid
    try:
        return str(await el.select_option(options, timeout=2000))
    except TimeoutError as e:
        return f"{type(e)}: {e.message}"

async def check(ref: str, checked: bool, page: CurrentPage) -> str:
    """
    Check or uncheck a checkbox.
    Args:
      ref: The ref found in see.
      checked: Set the checked val.
    """
    el = page.get_by_ref(ref).first
    not_valid = await validate_locator(el)
    if not_valid:
        return not_valid
    try:
        await el.set_checked(checked, timeout=2000)
        return "ok"
    except TimeoutError as e:
        return f"{type(e)}: {e.message}"
