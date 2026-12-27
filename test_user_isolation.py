import asyncio
from getpass import getpass

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

URL = "http://localhost:8000/mcp"


async def call_tool(token, tool_name, arguments=None):
    headers = {"Authorization": f"Bearer {token}"}

    async with streamablehttp_client(URL, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                tool_name,
                arguments=arguments or {}
            )

            if result.isError:
                raise RuntimeError(str(result.content))

            return result.content


async def main():
    token_a = getpass("User A JWT (hidden): ")
    token_b = getpass("User B JWT (hidden): ")

    print("\n1. Adding D0001 to User A's cart...")
    result_a = await call_tool(token_a, "add_to_cart", {
        "dish_id": "D0001",
        "quantity": 1
    })
    print(result_a)

    print("\n2. Checking User B's cart...")
    result_b = await call_tool(token_b, "view_cart")
    print(result_b)


if __name__ == "__main__":
    asyncio.run(main())
