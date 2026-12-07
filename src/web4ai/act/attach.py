
from web4ai.act.probe import probe
from web4ai.lifespan import CurrentPage


async def attach(selector: str, file: str, page: CurrentPage) -> str:
    """
    Attach a file.
    Args:
      selector: The selector found in see
      file: Absolute path to file to attach
    """
    el = await page.query_selector(selector)
    if not el:
        return "Element not found on page."
    info = await probe(el)

    if info["file"]:
        await el.set_input_files(file)
        return "ok"
    else:
        return "Input not of type file. Use see(type=file) to get the correct selector."

