import asyncio
from getpass import getpass

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    token_b = getpass("User B JWT (hidden): ")
    order_id = 4

    async with streamablehttp_client(
        "http://localhost:8000/mcp",
        headers={"Authorization": f"Bearer {token_b}"}
    ) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            print("\n1. User B attempts to track User A's order...")
            tracking = await session.call_tool(
                "track_order",
                arguments={"order_id": order_id}
            )

            for item in tracking.content:
                print(item.text)

            print("\nTracking error:", tracking.isError)

            print("\n2. User B attempts to cancel User A's order...")
            cancellation = await session.call_tool(
                "cancel_order",
                arguments={"order_id": order_id}
            )

            for item in cancellation.content:
                print(item.text)

            print("\nCancellation error:", cancellation.isError)

asyncio.run(main())
