from fastapi import FastAPI

from app.api.v1.router import apiRouter

app = FastAPI(title="Hello Dumka Agent")
app.include_router(apiRouter, prefix="/api/v1")
