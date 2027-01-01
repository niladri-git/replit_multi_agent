import json
from starlette.applications import Starlette
from a2a.helpers import get_message_text, new_task_from_user_message, new_text_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, TaskState
from weather_agent.service import get_weather
from shared.config import INTERNAL_BASE_URL


def extract_city(text: str) -> str:
    import re
    match = re.search(r"\b(?:in|for)\s+([A-Za-z][A-Za-z .'-]*?)(?:\s+and\s+(?:save|upload|push|store).*|[?.!,]|$)", text, re.I)
    if not match:
        raise ValueError("Please specify a city, for example: weather in Bengaluru")
    return match.group(1).strip()


class WeatherExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue, task.id, task.context_id)
        try:
            await updater.update_status(TaskState.TASK_STATE_WORKING, new_text_message("Getting weather information..."))
            question = get_message_text(context.message)
            city = extract_city(question)
            result = await get_weather(city)
            payload = json.dumps(result, ensure_ascii=False)
            await updater.add_artifact(parts=[new_text_part(payload, media_type="application/json")], name="weather_result")
            await updater.complete(message=new_text_message(payload))
        except Exception as exc:
            await updater.update_status(TaskState.TASK_STATE_FAILED, new_text_message(str(exc)))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("Cancellation is not supported")


card = AgentCard(
    name="Weather Agent",
    description="Retrieves current weather through Weather MCP and saves records locally.",
    version="2.0.0",
    supported_interfaces=[AgentInterface(url=f"{INTERNAL_BASE_URL}/weather/", protocol_binding="JSONRPC", protocol_version="1.0")],
    default_input_modes=["text/plain"],
    default_output_modes=["application/json", "text/plain"],
    capabilities=AgentCapabilities(streaming=True),
    skills=[AgentSkill(id="weather_analysis", name="Weather Analysis", description="Gets current weather and stores a JSON record.", tags=["weather", "open-meteo", "json"], examples=["What is the weather in Bengaluru?"])],
)
handler = DefaultRequestHandler(agent_executor=WeatherExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, "/")])
