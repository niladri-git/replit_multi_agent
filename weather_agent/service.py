import json
import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from shared.storage import append_weather_record

MCP_SERVER_FILE = Path(__file__).with_name("mcp_server.py")


async def get_weather(city: str) -> dict:
    params = StdioServerParameters(command=sys.executable, args=[str(MCP_SERVER_FILE)])
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            if "get_weather" not in [tool.name for tool in tools.tools]:
                raise RuntimeError("Weather MCP tool 'get_weather' was not found")
            result = await session.call_tool("get_weather", arguments={"city": city})
            if result.isError:
                raise RuntimeError("Weather MCP returned an error")
            text = "\n".join(item.text for item in (result.content or []) if hasattr(item, "text"))
            try:
                data = json.loads(text)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"Weather MCP returned invalid JSON: {text}") from exc
            if not isinstance(data, dict) or data.get("error"):
                raise RuntimeError(data.get("error", "Unexpected weather response"))
            records = append_weather_record(data)
            return {"status": "success", "data": data, "records": records}
