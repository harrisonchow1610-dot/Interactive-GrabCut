from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

from app.api.routes_sessions import (
    router as sessions_router
)

from app.api.routes_segment import (
    router as segmentation_router
)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="基于 GrabCut 的交互式图像分割系统",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.FRONTEND_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(
    sessions_router,
    prefix=settings.API_PREFIX
)


app.include_router(
    segmentation_router,
    prefix=settings.API_PREFIX
)


@app.get("/")
def root():

    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "message": "Backend is running",
    }


@app.get(f"{settings.API_PREFIX}/health")
def health_check():

    return {
        "success": True,
        "data": {
            "status": "healthy",
            "version": settings.APP_VERSION,
        },
    }

# Independent mask postprocessing API
from app.mask_postprocess import router as mask_postprocess_router
app.include_router(mask_postprocess_router, prefix="/api/v1")
