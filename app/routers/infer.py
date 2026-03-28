import uuid
import time
import io
import base64
import numpy as np
from pathlib import Path
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import Response
from app.models.schemas import InferenceResult
from app.services.dicom_parser import DicomParser
from app.services.preprocessor import Preprocessor
from app.services.inference import InferenceEngine
from PIL import Image
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Service singletons (initialized by main.py lifespan)
parser = DicomParser()
preprocessor = Preprocessor()
engine: InferenceEngine | None = None


def set_engine(e: InferenceEngine):
    global engine
    engine = e


@router.post("/infer", response_model=InferenceResult)
async def run_inference(file: UploadFile = File(...)):
    if engine is None or not engine.is_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")

    if not file.filename.lower().endswith((".dcm", ".dicom")):
        # Still try — many DICOM files have no extension
        logger.warning(f"File {file.filename} may not be DICOM, attempting parse anyway")

    start = time.perf_counter()

    try:
        data = await file.read()
        pixel_array, metadata = parser.parse_bytes(data)
    except Exception as e:
        logger.error(f"DICOM parse error: {e}")
        raise HTTPException(status_code=422, detail=f"Failed to parse DICOM: {str(e)}")

    try:
        tensor = preprocessor(pixel_array)
    except Exception as e:
        logger.error(f"Preprocessing error: {e}")
        raise HTTPException(status_code=422, detail=f"Preprocessing failed: {str(e)}")

    try:
        findings = engine.predict(tensor)
    except Exception as e:
        logger.error(f"Inference error: {e}")
        raise HTTPException(status_code=500, detail=f"Inference failed: {str(e)}")

    elapsed_ms = (time.perf_counter() - start) * 1000

    return InferenceResult(
        request_id=str(uuid.uuid4()),
        timestamp=datetime.now(timezone.utc),
        model_name=engine.model_name,
        model_version=engine.model_version,
        metadata=metadata,
        findings=findings,
        processing_time_ms=round(elapsed_ms, 2),
    )


SAMPLE_DIR = Path("/app/sample_data")

SAMPLES = {
    "normal_pa": {"file": "sample_normal_pa.dcm", "label": "Chest PA — Normal screening (Montgomery County)"},
    "shenzhen_normal": {"file": "sample_shenzhen_normal.dcm", "label": "Chest PA — Routine exam (Shenzhen Hospital)"},
    "shenzhen_findings": {"file": "sample_shenzhen_findings.dcm", "label": "Chest PA — Abnormal findings (Shenzhen Hospital)"},
}


@router.get("/samples")
async def list_samples():
    return [{"id": k, "label": v["label"]} for k, v in SAMPLES.items()]


@router.post("/samples/{sample_id}/infer", response_model=InferenceResult)
async def infer_sample(sample_id: str):
    if engine is None or not engine.is_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")
    if sample_id not in SAMPLES:
        raise HTTPException(status_code=404, detail=f"Sample '{sample_id}' not found")

    file_path = SAMPLE_DIR / SAMPLES[sample_id]["file"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Sample file missing from server")

    start = time.perf_counter()
    pixel_array, metadata = parser.parse(file_path)
    tensor = preprocessor(pixel_array)
    findings = engine.predict(tensor)
    elapsed_ms = (time.perf_counter() - start) * 1000

    return InferenceResult(
        request_id=str(uuid.uuid4()),
        timestamp=datetime.now(timezone.utc),
        model_name=engine.model_name,
        model_version=engine.model_version,
        metadata=metadata,
        findings=findings,
        processing_time_ms=round(elapsed_ms, 2),
    )


def _pixels_to_png(pixel_array: np.ndarray) -> bytes:
    """Window and render DICOM pixels to PNG."""
    if pixel_array.ndim == 3:
        pixel_array = pixel_array[pixel_array.shape[0] // 2]
    arr = pixel_array.astype(np.float64)
    lo, hi = np.percentile(arr, 1), np.percentile(arr, 99)
    arr = np.clip((arr - lo) / max(hi - lo, 1) * 255, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="L")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@router.post("/render")
async def render_upload(file: UploadFile = File(...)):
    """Render an uploaded DICOM file as a PNG image."""
    data = await file.read()
    pixel_array, _ = parser.parse_bytes(data)
    return Response(content=_pixels_to_png(pixel_array), media_type="image/png")


@router.get("/samples/{sample_id}/image")
async def sample_image(sample_id: str):
    """Render a sample DICOM as PNG."""
    if sample_id not in SAMPLES:
        raise HTTPException(status_code=404, detail="Sample not found")
    file_path = SAMPLE_DIR / SAMPLES[sample_id]["file"]
    pixel_array, _ = parser.parse(file_path)
    return Response(content=_pixels_to_png(pixel_array), media_type="image/png")
