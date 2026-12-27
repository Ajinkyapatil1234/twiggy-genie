import asyncio
from getpass import getpass

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    token = getpass("Paste your JWT token (input hidden): ")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        "http://localhost:8000/mcp",
        headers=headers
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            print("\nMCP authentication successful!")
            print("Server:", session)

            result = await session.list_tools()

            print("\nAvailable MCP tools:")
            for tool in result.tools:
                print(f"- {tool.name}")

            print("\nTesting search_restaurants...")
            response = await session.call_tool(
                "search_restaurants",
                arguments={
                    "city": "Bengaluru",
                    "veg_only": True
                }
            )

            for content in response.content:
                if hasattr(content, "text"):
                    print(content.text)


if __name__ == "__main__":
    asyncio.run(main())
