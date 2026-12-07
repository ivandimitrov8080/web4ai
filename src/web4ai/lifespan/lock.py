from asyncio import Lock

locks: dict[str, Lock] = {}

def lock(id: str) -> Lock:
    if id in locks:
        return locks[id]
    else:
        locks[id] = Lock()
        return locks[id]
