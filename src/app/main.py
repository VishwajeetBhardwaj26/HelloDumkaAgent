from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import apiRouter

app = FastAPI(title="Hello Dumka Agent - LLM Understand Only")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(apiRouter, prefix="/api/v1")
