from fastmcp import FastMCP

from web4ai.act import attach, click, go, release, see, type_text, select


def register_tools(mcp: FastMCP):
    mcp.tool(see.see)
    mcp.tool(go.go)
    mcp.tool(click.click)
    mcp.tool(click.hover)
    mcp.tool(type_text.type_text)
    mcp.tool(attach.attach)
    mcp.tool(release.release)
    mcp.tool(select.select)
    mcp.tool(select.check)
