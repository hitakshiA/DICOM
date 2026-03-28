import time
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.models.schemas import HealthResponse
from app.services.inference import InferenceEngine
from app.routers.infer import router as infer_router, set_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

START_TIME = time.time()
engine = InferenceEngine(device="cpu")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting RadFlow — loading model...")
    engine.load_model()
    set_engine(engine)
    logger.info("Model loaded. RadFlow ready.")
    yield
    logger.info("Shutting down RadFlow.")


app = FastAPI(
    title="RadFlow",
    description="DICOM Inference Microservice — Chest X-ray pathology detection",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(infer_router, prefix="/api/v1", tags=["inference"])


@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="ok",
        model_loaded=engine.is_loaded,
        version="0.1.0",
        uptime_seconds=round(time.time() - START_TIME, 2),
    )
