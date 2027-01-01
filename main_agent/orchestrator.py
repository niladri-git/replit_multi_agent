import json
import re
from shared.a2a_utils import call_agent, parse_json_payload
from shared.config import INTERNAL_BASE_URL

WEATHER_URL = f"{INTERNAL_BASE_URL}/weather"
GITHUB_URL = f"{INTERNAL_BASE_URL}/github"


def is_weather_request(question: str) -> bool:
    q = question.lower()

    # Remove filenames before checking for weather keywords
    q = re.sub(r'\b[\w.-]+\.json\b', '', q)

    return any(
        word in q
        for word in ("weather", "temperature", "forecast", "humidity")
    )


def is_github_request(question: str) -> bool:
    q = question.lower()
    has_target = "github" in q or "repository" in q or "repo" in q
    has_action = any(word in q for word in ("save", "upload", "push", "store", "commit"))
    return has_target and has_action


def extract_city(question: str) -> str:
    match = re.search(r"\b(?:in|for)\s+([A-Za-z][A-Za-z .'-]*?)(?:\s+and\s+(?:save|upload|push|store).*|[?.!,]|$)", question, re.I)
    if not match:
        raise ValueError("Please include a city, for example: What is the weather in Bengaluru?")
    return match.group(1).strip()


async def process_question(question: str) -> dict:
    weather = is_weather_request(question)
    github = is_github_request(question)
    if weather and github:
        city = extract_city(question)
        weather_text = await call_agent(WEATHER_URL, f"What is the weather in {city}?")
        weather_result = parse_json_payload(weather_text)
        if weather_result.get("status") != "success":
            raise RuntimeError("Weather Agent did not return a successful result")
        github_request = {
            "action": "upload_weather",
            "filename": "weather_records.json",
            "data": weather_result["data"],
            "records": weather_result["records"],
        }
        github_text = await call_agent(GITHUB_URL, json.dumps(github_request, ensure_ascii=False))
        github_result = parse_json_payload(github_text)
        return {"status": "success", "workflow": "weather_and_github", "weather": weather_result["data"], "github": github_result}

    if weather:
        city = extract_city(question)
        weather_text = await call_agent(WEATHER_URL, f"What is the weather in {city}?")
        result = parse_json_payload(weather_text)
        return {"status": "success", "workflow": "weather_only", "weather": result["data"], "local_storage": "saved"}

    if github:
        github_text = await call_agent(GITHUB_URL, question)
        result = parse_json_payload(github_text)
        return {"status": "success", "workflow": "github_only", "github": result}

    raise ValueError("I could not identify the workflow. Try a weather request, a GitHub upload request, or a combined weather-and-GitHub request.")
