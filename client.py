# ruff: noqa
from asyncio import TaskGroup, run

from fastmcp import Client

SERVER = "http://127.0.0.1:5353/mcp"
client = Client(SERVER)

def go(url: str, id: int):
    return client.call_tool("go", {"url": url}, meta={"agent_id": id})

def see(id: int):
    return client.call_tool("see", meta={"agent_id": id})

def type_text(ref: str, text: str, id: int):
    return client.call_tool("type_text", {"ref": ref, "text": text}, meta={"agent_id": id})

def attach(ref: str, file: str, id: int):
    return client.call_tool("attach", {"ref": ref, "file": file}, meta={"agent_id": id})

def release(id: int):
    return client.call_tool("release", meta={"agent_id": id})

async def call_page(id):
    #print((await client.call_tool("search", {"query": "nixos wiki"})).content[0].text)
    async with TaskGroup() as tg:
        tg.create_task(go("https://demo.automationtesting.in/Register.html", id))
        tg.create_task(see(id))
        #tg.create_task(type_text("html > body > section > div > div > div:nth-of-type(2) > form > div:nth-of-type(2) > div > textarea", "/home/ivand/pic/carb.jpg", id))
        #tg.create_task(attach("#imagesrc", "/home/ivand/pic/carb.jpg", id))
        #tg.create_task(release(id))

async def main():
    async with client:
        async with TaskGroup() as tg:
            for i in range(10):
                tg.create_task(call_page(i))

run(main())
