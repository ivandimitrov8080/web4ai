from typing import Optional

from web4ai.lifespan import CurrentPage

async def see(page: CurrentPage, depth: Optional[int] = None, boxes: Optional[bool] = None) -> str:
    """
    Get the page contents.
    Args:
        boxes : Union[bool, None]
            When `true`, appends each element's bounding box as `[box=x,y,width,height]` to the snapshot. Coordinates are
            relative to the viewport, in CSS pixels, as returned by
            [`Element.getBoundingClientRect()`](https://developer.mozilla.org/en-US/docs/Web/API/Element/getBoundingClientRect).
            Defaults to `false`.
        depth : Union[int, None]
            When specified, limits the depth of the snapshot.

    """
    return await page.aria_snapshot(mode='ai', depth=depth, boxes=boxes)
