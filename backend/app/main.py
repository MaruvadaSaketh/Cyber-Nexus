from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.analytics import router as analytics_router
from app.api.flags import router as flags_router
from app.api.inventory import router as inventory_router
from app.api.meta import router as meta_router
from app.api.overview import router as overview_router
from app.api.shipments import router as shipments_router
from app.api.suppliers import router as suppliers_router
from app.data.loader import DatasetUnavailableError, get_dataset


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        get_dataset()
    except DatasetUnavailableError:
        pass
    yield


app = FastAPI(
    title="SupplyChainIQ API",
    description="AI-Powered Supply Chain Decision Intelligence",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(flags_router)
app.include_router(meta_router)
app.include_router(overview_router)
app.include_router(shipments_router)
app.include_router(inventory_router)
app.include_router(suppliers_router)
app.include_router(analytics_router)


@app.middleware("http")
async def no_store_api_responses(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def root():
    return {
        "project": "SupplyChainIQ",
        "status": "running",
        "message": "AI supply-chain decision intelligence API",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
