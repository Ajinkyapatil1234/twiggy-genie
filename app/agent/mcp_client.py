import os
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://localhost:8000/mcp"
)


class TwiggyMCPClient:

    def __init__(self, access_token: str):
        if not access_token:
            raise ValueError("MCP access token is required.")

        self.access_token = access_token

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any]
    ) -> dict:

        headers = {
            "Authorization": f"Bearer {self.access_token}"
        }

        async with streamablehttp_client(
            MCP_SERVER_URL,
            headers=headers
        ) as (read_stream, write_stream, _):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                result = await session.call_tool(
                    tool_name,
                    arguments=arguments
                )

                content = [
                    item.text
                    for item in result.content
                    if hasattr(item, "text")
                ]

                return {
                    "tool_name": tool_name,
                    "is_error": result.isError,
                    "content": content
                }
