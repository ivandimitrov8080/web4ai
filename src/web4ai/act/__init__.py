from fastmcp import FastMCP

from web4ai.act import attach, click, go, release, see, type_text


def register_tools(mcp: FastMCP):
    mcp.tool(see.see)
    mcp.tool(go.go)
    mcp.tool(click.click)
    mcp.tool(type_text.type_text)
    mcp.tool(attach.attach)
    mcp.tool(release.release)
