import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server = StdioServerParameters(
        command="python",
        args=["-m", "app.mcp.server"]
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            result = await session.list_tools()

            print("\nTWIGGY GENIE MCP TOOLS")
            print("---------------------")

            for tool in result.tools:
                print("-", tool.name)

            print("\nTotal tools:", len(result.tools))


if __name__ == "__main__":
    asyncio.run(main())