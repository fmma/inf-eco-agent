#!/usr/bin/env python3
"""Start the MCP server over stdio as a client would, list its tools and call each one."""
import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

SERVER = Path(__file__).resolve().parent / "mcp_server.py"


async def main():
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)], env=dict(os.environ))
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        print("tools:", [t.name for t in (await s.list_tools()).tools])
        for name, args in (("streams", {}), ("query", {"sql": "select kind, count(*) n from items group by 1 order by 2 desc"}),
                           ("query", {"sql": "drop view items"}), ("item", {"item_id": "pr/6254"}), ("schema", {})):
            res = await s.call_tool(name, args)
            text = res.content[0].text
            print(f"--- {name} {args}\n{text[:700]}")


asyncio.run(main())
