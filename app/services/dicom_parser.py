import pydicom
import numpy as np
from pydicom.pixel_data_handlers.util import apply_modality_lut, apply_voi_lut
from pathlib import Path
from app.models.schemas import DicomMetadata
import logging

logger = logging.getLogger(__name__)


class DicomParser:
    """Parses DICOM files and extracts metadata + pixel data."""

    SUPPORTED_MODALITIES = {"CT", "CR", "DX", "MR", "XA"}

    def parse(self, file_path: str | Path) -> tuple[np.ndarray, DicomMetadata]:
        ds = pydicom.dcmread(str(file_path))
        metadata = self._extract_metadata(ds)
        pixel_array = self._extract_pixels(ds)
        return pixel_array, metadata

    def parse_bytes(self, data: bytes) -> tuple[np.ndarray, DicomMetadata]:
        from io import BytesIO
        ds = pydicom.dcmread(BytesIO(data))
        metadata = self._extract_metadata(ds)
        pixel_array = self._extract_pixels(ds)
        return pixel_array, metadata

    def _extract_metadata(self, ds: pydicom.Dataset) -> DicomMetadata:
        def safe_get(attr: str, default=None):
            val = getattr(ds, attr, default)
            if val is not None and hasattr(val, "original_string"):
                return str(val)
            return val if val != "" else default

        pixel_spacing = None
        if hasattr(ds, "PixelSpacing") and ds.PixelSpacing:
            pixel_spacing = [float(x) for x in ds.PixelSpacing]

        return DicomMetadata(
            patient_id=safe_get("PatientID"),
            patient_name=str(safe_get("PatientName", "")),
            study_date=safe_get("StudyDate"),
            modality=safe_get("Modality"),
            study_description=safe_get("StudyDescription"),
            series_description=safe_get("SeriesDescription"),
            institution_name=safe_get("InstitutionName"),
            manufacturer=safe_get("Manufacturer"),
            rows=safe_get("Rows"),
            columns=safe_get("Columns"),
            pixel_spacing=pixel_spacing,
            slice_thickness=float(ds.SliceThickness) if hasattr(ds, "SliceThickness") and ds.SliceThickness else None,
            sop_instance_uid=safe_get("SOPInstanceUID"),
        )

    def _extract_pixels(self, ds: pydicom.Dataset) -> np.ndarray:
        if not hasattr(ds, "PixelData"):
            raise ValueError("DICOM file contains no pixel data")

        pixel_array = ds.pixel_array.astype(np.float32)

        # Apply modality LUT only (rescale slope/intercept for Hounsfield units)
        # Skip VOI LUT — the ML preprocessor handles its own normalization
        try:
            pixel_array = apply_modality_lut(pixel_array, ds).astype(np.float32)
        except Exception:
            logger.debug("Modality LUT not applicable, using raw pixels")

        # Handle MONOCHROME1 (inverted) — convert to MONOCHROME2
        photometric = getattr(ds, "PhotometricInterpretation", "MONOCHROME2")
        if photometric == "MONOCHROME1":
            pixel_array = pixel_array.max() - pixel_array

        return pixel_array
