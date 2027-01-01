# Multi-Agent Weather + GitHub Demo

A single FastAPI deployment hosts three logically independent components: the Main Agent, Weather Agent, and GitHub Agent. The two specialist agents expose separate A2A endpoints and Agent Cards. The Main Agent orchestrates them through A2A. The Weather Agent invokes a local STDIO Weather MCP server (Open-Meteo); the GitHub Agent invokes the remote GitHub MCP server.

## Workflows

- Weather only: retrieves weather and appends the record to `data/weather_records.json`.
- GitHub only: uploads the existing local `data/weather_records.json` file.
- Weather + GitHub: retrieves weather, saves locally, passes structured JSON (including the records list) to the GitHub Agent over A2A, and uploads it through GitHub MCP.

## Local setup (PowerShell)

```powershell
cd C:\Workspaces\replit_multi_agent

py -m venv .venv
.\.venv\Scripts\Activate.ps1

python.exe -m pip install --upgrade pip
pip install -r requirements.txt

Copy-Item .env.example .env
```

Edit `.env` with your GitHub owner, repository, branch, and token. Never commit `.env` or share the token. Then start the single application:

```powershell
python main.py
```

Open `http://127.0.0.1:8000/docs` and POST to `/ask` with:

```json
{"question":"Tell me the current weather in Bengaluru and save the result to GitHub."}
```

Other examples:

```json
{"question":"What is the weather in Bengaluru?"}
```

```json
{"question":"Upload weather_records.json to GitHub."}
```

## Replit

Import this project into one Replit app. Set these values under Replit Secrets (do not put the token in source code): `GITHUB_OWNER`, `GITHUB_REPO`, `GITHUB_BRANCH`, `GITHUB_PERSONAL_ACCESS_TOKEN`, and optionally `GITHUB_FILE_PATH`, `GITHUB_MCP_URL`.

Use `python main.py` as the run command. Replit should provide `PORT`; the app binds to `0.0.0.0`. The Weather and GitHub A2A services are mounted internally at `/weather` and `/github`; only the Main Agent API needs to be exposed publicly. Availability, sleeping, and usage limits depend on Replit's current free plan and publishing policy.

## API endpoints

- `GET /health`
- `POST /ask`
- Weather A2A endpoint mounted at `/weather/`
- GitHub A2A endpoint mounted at `/github/`

## Data contract

Weather Agent returns a JSON envelope with `status`, `data`, and `records`. Main Agent forwards the structured weather data and records list to GitHub Agent in an A2A text part containing JSON. This avoids asking GitHub Agent to infer data from a vague instruction. A2A still carries the message; JSON is the payload format.
