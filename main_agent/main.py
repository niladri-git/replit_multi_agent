from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from starlette.middleware.cors import CORSMiddleware
from weather_agent.server import app as weather_a2a_app
from github_agent.server import app as github_a2a_app
from main_agent.orchestrator import process_question
from shared.config import APP_HOST, APP_PORT

app = FastAPI(title="Replit-Agent Weather and GitHub Demo", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

# Each logical agent has its own A2A endpoint and Agent Card, mounted in this deployment.
app.mount("/weather", weather_a2a_app)
app.mount("/github", github_a2a_app)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, description="Natural-language request for the agents")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "replit-agent-demo"}


@app.post("/ask")
async def ask(request: AskRequest):
    try:
        return await process_question(request.question)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main_agent.main:app", host=APP_HOST, port=APP_PORT, reload=False)
