from enum import Enum

from web4ai.lifespan import CurrentPage
from web4ai.util import get_project_root


class SeeMode(Enum):
    ARIA = "aria"
    ACTIONABLE = "actionable"

class SeeType(Enum):
    ALL = "all"
    CLICK = "click"
    SELECT = "select"
    FILL = "fill"
    TOGGLE = "toggle"
    NAGIVATE = "navigate"
    FILE = "file"

with open(f"{get_project_root()}/src/see.js", "r") as f:
    SEE = f.read()

async def see(page: CurrentPage, mode: SeeMode = SeeMode.ACTIONABLE, type: SeeType = SeeType.ALL) -> str:
    """
    Get the page contents depending on the mode.
    Args:
      mode:
        ACTIONABLE: return a structure representing all actionable elements with their css selectors.
        ARIA: return an aria snapshot of the page.
      type: The type of html elements to return
    """
    match mode:
        case SeeMode.ARIA:
            return await page.aria_snapshot()
        case SeeMode.ACTIONABLE:
            return await page.evaluate(SEE, type.value) or "No such type exists on this page."

