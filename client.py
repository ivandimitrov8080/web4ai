# ruff: noqa
from asyncio import TaskGroup, run
from re import search
from fastmcp import Client
from fastmcp.client.client import CallToolResult
from mcp_types import TextContent
import json
SERVER = "http://127.0.0.1:5353/mcp"
client = Client(SERVER)

def get_tool_text(result: CallToolResult):
    content = result.content[0]
    if isinstance(content, TextContent):
        return content.text
    return ""

def get_ref(text: str, content: str) -> str:
    for l in content.splitlines():
        if text in l:
            ref = search("\\[ref=(.*)\\]", l)
            return ref.group(1) if ref else ""
    return ""

async def show_schema():
    async with Client("http://127.0.0.1:5353/mcp") as client:
        tools = await client.list_tools()
        schemas = list(map(lambda t: {"name": t.name,
                                      "description": t.description,
                                      "input": t.input_schema}, tools))
        print(json.dumps(schemas, indent=2))

def go(url: str, id: int):
    return client.call_tool("go", {"url": url}, meta={"agent_id": id})

def see(id: int):
    return client.call_tool("see", meta={"agent_id": id})

def type_text(ref: str, text: str, id: int):
    return client.call_tool("type_text", {"ref": ref, "text": text}, meta={"agent_id": id})

def attach(ref: str, file: str, id: int):
    return client.call_tool("attach", {"ref": ref, "files": [file]}, meta={"agent_id": id})

def release(id: int):
    return client.call_tool("release", meta={"agent_id": id})

def fetch(url: str):
    return client.call_tool("fetch", {"url": url})

async def call_page(id):
    #print((await client.call_tool("search", {"query": "nixos wiki"})).content[0].text)
    async with TaskGroup() as tg:
        await go("https://demo.automationtesting.in/Register.html", id)
        #tg.create_task(type_text("html > body > section > div > div > div:nth-of-type(2) > form > div:nth-of-type(2) > div > textarea", "/home/ivand/pic/carb.jpg", id))
        ref = get_ref("Choose File", get_tool_text(await tg.create_task(see(id))))
        print(ref or "No ref")
        print(get_tool_text(await attach(ref, "/home/ivand/pic/wd.jpg", id)))
        #tg.create_task(release(id))

async def call_act(client):
    async with TaskGroup() as tg:
        await show_schema()
        print(await client.call_tool("fetch", {"url": "https://www.httpbin.org/forms/post"}))
        for i in range(1):
            tg.create_task(call_page(i))

async def main():
    async with client:
        print(get_tool_text(await fetch("https://www.httpbin.org/forms/post")))
        print(get_tool_text(await go("https://www.httpbin.org/forms/post", 0)))
        #await call_act(client)

run(main())
