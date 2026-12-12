from pathlib import Path

from patchright.async_api import TimeoutError

from web4ai.act.validate import validate_locator
from web4ai.lifespan import CurrentPage


async def attach(ref: str, files: list[str], page: CurrentPage) -> str:
    """
    Attach one or multiple files.
    Args:
      ref: The ref found in see
    """
    valid = list(filter(lambda f: Path(f).exists(), files))
    invalid = list(filter(lambda f: f not in valid, files))
    el = page.get_by_ref(ref).first
    not_valid = await validate_locator(el)
    if not_valid:
        return not_valid
    try:
        async with page.expect_file_chooser() as fc:
            await el.click()
            chooser = await fc.value
            await chooser.set_files(valid)
        if invalid:
            return f"The following files were not found on disk {invalid}"
        return "ok"
    except TimeoutError as e:
        return f"{type(e)}: {e.message}"
