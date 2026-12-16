"""Call the shop MCP server by hand, with no AI. This is exactly what an agent does.

  uv run src/explore.py                                  list the tools
  uv run src/explore.py get_order order_id=1002          call a tool
  uv run src/explore.py issue_refund order_id=1002 amount=10
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

import student_files

# How to start the server: run shop_server.py with the same Python that runs this script.
SERVER = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).parent / "shop_server.py")])


def parse_args(pairs: list[str]) -> dict:
    """Turn ["order_id=1042", "amount=10"] into {"order_id": 1042, "amount": 10}."""
    args = {}
    for pair in pairs:
        key, _, value = pair.partition("=")
        try:
            args[key] = json.loads(value)  # numbers, true/false
        except json.JSONDecodeError:
            args[key] = value  # plain text, like an email
    return args


async def main() -> None:
    # Start the server and open an MCP connection to it.
    async with Client(SERVER) as client:
        if len(sys.argv) < 2:
            # MCP request "tools/list": ask the server which tools it offers.
            result = await client.list_tools()
            for tool in result.tools:
                params = tool.input_schema.get("properties", {})
                print(f"{tool.name}({', '.join(params)})\n    {tool.description}")
                for name, schema in params.items():
                    if schema.get("description"):
                        print(f"    {name}: {schema['description']}")
            return

        # MCP request "tools/call": run one tool with arguments.
        result = await client.call_tool(sys.argv[1], parse_args(sys.argv[2:]))
        for part in result.content:
            print(part.text)
        if result.is_error:
            print("(the tool returned an error)")


student_files.read_tools()  # a mistake in these files stops here, with a clear message
student_files.read_rules()
asyncio.run(main())
