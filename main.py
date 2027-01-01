from main_agent.main import app

if __name__ == "__main__":
    import uvicorn
    from shared.config import APP_HOST, APP_PORT
    uvicorn.run(app, host=APP_HOST, port=APP_PORT)
