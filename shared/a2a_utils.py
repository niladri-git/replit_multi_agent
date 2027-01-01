import json
import uuid
import httpx
from a2a.client import A2ACardResolver, create_client, ClientConfig
from a2a.types import Message, Part, Role, SendMessageRequest, TaskState


def _part_text(part) -> str:
    value = getattr(part, "text", None)
    if value is None:
        value = getattr(getattr(part, "root", None), "text", None)
    return value or ""


def message_text(message) -> str:
    return "\n".join(_part_text(p) for p in (getattr(message, "parts", None) or []) if _part_text(p))


def artifact_text(artifact) -> str:
    return "\n".join(_part_text(p) for p in (getattr(artifact, "parts", None) or []) if _part_text(p))


async def call_agent(base_url: str, instruction: str) -> str:
    timeout = httpx.Timeout(120.0)
    async with httpx.AsyncClient(timeout=timeout) as http_client:
        resolver = A2ACardResolver(httpx_client=http_client, base_url=base_url)
        card = await resolver.get_agent_card()
        client = await create_client(card, ClientConfig(httpx_client=http_client, streaming=True))
        message = Message(
            role=Role.ROLE_USER,
            parts=[Part(text=instruction)],
            message_id=str(uuid.uuid4()),
        )
        request = SendMessageRequest(message=message)
        collected: list[str] = []
        failed = False
        completed = False

        try:
            async for chunk in client.send_message(request):
                event = getattr(chunk, "root", chunk)
                task = getattr(event, "task", None)
                if task is None and hasattr(event, "status") and hasattr(event, "id"):
                    task = event
                if task is not None:
                    for artifact in getattr(task, "artifacts", None) or []:
                        text = artifact_text(artifact)
                        if text:
                            collected.append(text)
                    status = getattr(task, "status", None)
                    if status:
                        msg = message_text(getattr(status, "message", None))
                        if msg:
                            collected.append(msg)
                        state = getattr(status, "state", None)
                        failed = failed or state == TaskState.TASK_STATE_FAILED
                        completed = completed or state == TaskState.TASK_STATE_COMPLETED
                direct = getattr(event, "message", None)
                if direct:
                    text = message_text(direct)
                    if text:
                        collected.append(text)
                update = getattr(event, "status_update", None)
                if update:
                    status = getattr(update, "status", None)
                    if status:
                        text = message_text(getattr(status, "message", None))
                        if text:
                            collected.append(text)
                        state = getattr(status, "state", None)
                        failed = failed or state == TaskState.TASK_STATE_FAILED
                        completed = completed or state == TaskState.TASK_STATE_COMPLETED
                    completed = completed or bool(getattr(update, "final", False))
        finally:
            await client.close()

        if failed:
            raise RuntimeError("Agent reported task failure: " + "\n".join(dict.fromkeys(collected)))
        result = "\n".join(dict.fromkeys(x.strip() for x in collected if x and x.strip())).strip()
        if not result:
            raise RuntimeError("Agent returned no response")
        return result


def parse_json_payload(text: str):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                pass
    raise ValueError("Agent response did not contain valid JSON")
