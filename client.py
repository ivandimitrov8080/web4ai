# ruff: noqa
from asyncio import TaskGroup, run

from fastmcp import Client

SERVER = "http://127.0.0.1:5353/mcp"
client = Client(SERVER)

def go(url: str, id: int):
    return client.call_tool("go", {"url": url}, meta={"agent_id": id})

def see(type: str, id: int):
    return client.call_tool("see", {"type": type}, meta={"agent_id": id})

def attach(selector: str, file: str, id: int):
    return client.call_tool("attach", {"selector": selector, "file": file}, meta={"agent_id": id})

def release(id: int):
    return client.call_tool("release", meta={"agent_id": id})

async def call_page(id):
    #print((await client.call_tool("search", {"query": "nixos wiki"})).content[0].text)
    async with TaskGroup() as tg:
        tg.create_task(go("https://demo.automationtesting.in/Register.html", id))
        tg.create_task(see("all", id))
        tg.create_task(attach("#imagesrc", "/home/ivand/pic/carb.jpg", id))
        tg.create_task(release(id))

    #print((await client.call_tool("click", {"selector": "#job-1137387 > td:nth-of-type(5) > a"}, meta={"page": id})).content[0].text)
async def main():
    async with client:
        async with TaskGroup() as tg:
            for i in range(10):
                tg.create_task(call_page(i))

run(main())
