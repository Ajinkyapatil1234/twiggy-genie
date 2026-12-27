def mcp_tool_to_groq(tool) -> dict:
    """
    Convert an MCP tool definition into
    Groq/OpenAI-compatible function format.
    """

    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": tool.inputSchema
        }
    }


def mcp_tools_to_groq(tools) -> list[dict]:
    return [
        mcp_tool_to_groq(tool)
        for tool in tools
    ]
