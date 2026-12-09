from patchright.async_api import Error

from patchright.async_api import Locator


async def validate_locator(loc: Locator) -> str | None:
    try:
        await loc.normalize()
    except Error as e:
        return f"Ref not found. Run see again. ({e.message})"

async def validate_type_text(text: str, loc: Locator) -> str | None:
    if text == "":
        return "Cannot insert empty or blank text."
    return await validate_locator(loc)

