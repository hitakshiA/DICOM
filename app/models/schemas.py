from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class DicomMetadata(BaseModel):
    patient_id: Optional[str] = None
    patient_name: Optional[str] = None
    study_date: Optional[str] = None
    modality: Optional[str] = None
    study_description: Optional[str] = None
    series_description: Optional[str] = None
    institution_name: Optional[str] = None
    manufacturer: Optional[str] = None
    rows: Optional[int] = None
    columns: Optional[int] = None
    pixel_spacing: Optional[list[float]] = None
    slice_thickness: Optional[float] = None
    sop_instance_uid: Optional[str] = None


class Finding(BaseModel):
    label: str
    confidence: float = Field(ge=0.0, le=1.0)
    severity: str = Field(description="normal | mild | moderate | severe")


class InferenceResult(BaseModel):
    request_id: str
    timestamp: datetime
    model_name: str
    model_version: str
    metadata: DicomMetadata
    findings: list[Finding]
    processing_time_ms: float
    status: str = "success"


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    version: str
    uptime_seconds: float
