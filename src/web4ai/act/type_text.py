from patchright.async_api import TimeoutError

from web4ai.act.validate import validate_type_text
from web4ai.lifespan import CurrentPage


async def type_text(ref: str, text: str, page: CurrentPage) -> str:
    """
    Type text into an element.
    Args:
      ref: The ref found in aria_snapshot
    """
    text = text.strip()
    el = page.get_by_ref(ref).first
    not_valid = await validate_type_text(text, el)
    if not_valid:
        return not_valid
    try:
        await el.press_sequentially(text, timeout=2000)
        return "ok"
    except TimeoutError as e:
        return f"{type(e)}: {e.message}"
