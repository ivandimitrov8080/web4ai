from asyncio import Lock

locks: dict[str, Lock] = {}

def lock(agent_id: str) -> Lock:
    if agent_id in locks:
        return locks[agent_id]
    else:
        locks[agent_id] = Lock()
        return locks[agent_id]
