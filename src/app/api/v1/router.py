from fastapi import APIRouter
from app.api.v1.routes import queryRoute


apiRouter = APIRouter()
apiRouter.include_router(queryRoute.router)
