from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import apiRouter
from app.database.connection import initMongo


@asynccontextmanager
async def lifespan(_: FastAPI):
    initMongo()
    yield


app = FastAPI(title="Hello Dumka Agent", lifespan=lifespan)
app.include_router(apiRouter, prefix="/api/v1")
