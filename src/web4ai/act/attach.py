from patchright.async_api import TimeoutError

from web4ai.act.validate import validate_locator
from web4ai.lifespan import CurrentPage


async def attach(ref: str, files: list[str], page: CurrentPage) -> str:
    """
    Attach one or multiple files.
    Args:
      ref: The ref found in see
    """
    el = page.get_by_ref(ref).first
    not_valid = await validate_locator(el)
    if not_valid:
        return not_valid
    try:
        async with page.expect_file_chooser() as fc:
            await el.click()
            chooser = await fc.value
            await chooser.set_files(files)
        return "ok"
    except TimeoutError as e:
        return f"{type(e)}: {e.message}"
