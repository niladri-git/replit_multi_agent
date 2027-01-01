import json
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from shared.config import GITHUB_OWNER, GITHUB_REPO, GITHUB_BRANCH, GITHUB_TOKEN, GITHUB_FILE_PATH, GITHUB_MCP_URL
from shared.storage import read_records


def validate_github_config() -> None:
    missing = [name for name, value in {
        "GITHUB_OWNER": GITHUB_OWNER,
        "GITHUB_REPO": GITHUB_REPO,
        "GITHUB_PERSONAL_ACCESS_TOKEN": GITHUB_TOKEN,
    }.items() if not value]
    if missing:
        raise ValueError("Missing Replit Secrets/environment variables: " + ", ".join(missing))


async def upload_records(records: list[dict]) -> str:
    validate_github_config()
    content = json.dumps(records, indent=2, ensure_ascii=False)
    headers = {"Authorization": f"Bearer {GITHUB_TOKEN}"}
    async with httpx.AsyncClient(headers=headers, timeout=httpx.Timeout(120.0)) as http_client:
        async with streamable_http_client(GITHUB_MCP_URL, http_client=http_client) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools = await session.list_tools()
                names = [tool.name for tool in tools.tools]
                if "push_files" not in names:
                    raise RuntimeError("GitHub MCP tool 'push_files' is unavailable")
                result = await session.call_tool("push_files", arguments={
                    "owner": GITHUB_OWNER,
                    "repo": GITHUB_REPO,
                    "branch": GITHUB_BRANCH,
                    "message": "Update weather records",
                    "files": [{"path": GITHUB_FILE_PATH, "content": content}],
                })
                if result.isError:
                    raise RuntimeError("GitHub MCP upload failed: " + str(result.content))
                return "\n".join(item.text for item in (result.content or []) if hasattr(item, "text")) or "GitHub MCP upload completed."


async def upload_local_file() -> tuple[list[dict], str]:
    records = read_records()
    if not records:
        raise ValueError("No local weather records found. Run a weather request first.")
    return records, await upload_records(records)
