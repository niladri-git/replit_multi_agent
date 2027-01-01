import json
from starlette.applications import Starlette
from a2a.helpers import get_message_text, new_task_from_user_message, new_text_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, TaskState
from github_agent.service import upload_local_file, upload_records
from shared.config import INTERNAL_BASE_URL, GITHUB_OWNER, GITHUB_REPO, GITHUB_BRANCH, GITHUB_FILE_PATH


class GitHubExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue, task.id, task.context_id)
        try:
            await updater.update_status(TaskState.TASK_STATE_WORKING, new_text_message("GitHub Agent is processing the upload."))
            instruction = get_message_text(context.message).strip()
            try:
                payload = json.loads(instruction)
            except json.JSONDecodeError:
                payload = None
            if isinstance(payload, dict) and payload.get("action") == "upload_weather":
                records = payload.get("records")
                if not isinstance(records, list):
                    data = payload.get("data")
                    if not isinstance(data, dict):
                        raise ValueError("upload_weather requires a data object or records list")
                    records = [data]
                upload_result = await upload_records(records)
            else:
                records, upload_result = await upload_local_file()
            response = {
                "status": "success",
                "message": "File uploaded successfully",
                "repository": f"{GITHUB_OWNER}/{GITHUB_REPO}",
                "branch": GITHUB_BRANCH,
                "filename": GITHUB_FILE_PATH,
                "record_count": len(records),
                "mcp_response": upload_result,
            }
            response_text = json.dumps(response, ensure_ascii=False)
            await updater.add_artifact(parts=[new_text_part(response_text, media_type="application/json")], name="github_upload_result")
            await updater.complete(message=new_text_message(response_text))
        except Exception as exc:
            await updater.update_status(TaskState.TASK_STATE_FAILED, new_text_message(f"GitHub Agent failed: {exc}"))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("Cancellation is not supported")


card = AgentCard(
    name="GitHub Agent",
    description="Uploads weather JSON records to GitHub using the remote GitHub MCP server.",
    version="2.0.0",
    supported_interfaces=[AgentInterface(url=f"{INTERNAL_BASE_URL}/github/", protocol_binding="JSONRPC", protocol_version="1.0")],
    default_input_modes=["text/plain", "application/json"],
    default_output_modes=["application/json", "text/plain"],
    capabilities=AgentCapabilities(streaming=True),
    skills=[AgentSkill(id="github_upload", name="GitHub Upload", description="Uploads weather records using GitHub MCP.", tags=["github", "upload", "json", "mcp"], examples=["Upload weather_records.json to GitHub."])],
)
handler = DefaultRequestHandler(agent_executor=GitHubExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, "/")])
