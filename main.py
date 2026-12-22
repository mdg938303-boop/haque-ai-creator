import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(
    title="HAQUE AI CREATOR",
    description="AI Content Creation and Automation Platform",
    version="1.0.0"
)


class CommandRequest(BaseModel):
    command: str


@app.get("/")
def home():
    return {
        "name": "HAQUE AI CREATOR",
        "version": "1.0.0",
        "status": "online"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.post("/api/command")
def process_command(data: CommandRequest):
    command = data.command.strip()

    if not command:
        raise HTTPException(
            status_code=400,
            detail="Command cannot be empty"
        )

    return {
        "success": True,
        "message": "Command received successfully",
        "command": command,
        "next_step": "AI agent integration pending"
    }
