"""Convert real chest X-ray PNG images into proper DICOM files.

Uses images from NIH/NLM public chest X-ray datasets:
- Montgomery County (MCUCXR) — US clinical chest X-rays
- Shenzhen Hospital (CHNCXR) — Chinese clinical chest X-rays
Both are de-identified and publicly released for research.
"""
import numpy as np
from PIL import Image
import pydicom
from pydicom.dataset import Dataset, FileDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid
import datetime
import os
import glob

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(SCRIPT_DIR, "..", "sample_data", "raw")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "..", "sample_data")

SAMPLES = [
    {
        "src": "normal_1.png",
        "filename": "sample_normal_pa.dcm",
        "patient_id": "NLM-MC-0001",
        "patient_name": "MONTGOMERY^CASE-001",
        "study_desc": "Chest PA — Normal screening",
        "series_desc": "PA Erect",
        "sex": "M",
        "age": "045Y",
        "institution": "Montgomery County, MD",
    },
    {
        "src": "shenzhen_1.png",
        "filename": "sample_shenzhen_normal.dcm",
        "patient_id": "NLM-SZ-0001",
        "patient_name": "SHENZHEN^CASE-001",
        "study_desc": "Chest PA — Routine examination",
        "series_desc": "PA Standing",
        "sex": "F",
        "age": "032Y",
        "institution": "Shenzhen No.3 Hospital",
    },
    {
        "src": "shenzhen_abnormal.png",
        "filename": "sample_shenzhen_findings.dcm",
        "patient_id": "NLM-SZ-0002",
        "patient_name": "SHENZHEN^CASE-002",
        "study_desc": "Chest PA — Follow-up, abnormal findings",
        "series_desc": "PA Erect",
        "sex": "M",
        "age": "058Y",
        "institution": "Shenzhen No.3 Hospital",
    },
]


def png_to_dicom(sample: dict):
    src_path = os.path.join(RAW_DIR, sample["src"])
    dst_path = os.path.join(OUTPUT_DIR, sample["filename"])

    if not os.path.exists(src_path):
        print(f"  SKIP: {src_path} not found")
        return

    # Load and convert to grayscale
    img = Image.open(src_path).convert("L")

    # Resize to reasonable DICOM size (keep aspect ratio, max 2048)
    max_dim = 2048
    ratio = min(max_dim / img.width, max_dim / img.height)
    if ratio < 1:
        img = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS)

    pixel_array = np.array(img, dtype=np.uint16)
    # Scale to 12-bit range
    pixel_array = (pixel_array.astype(np.float64) / 255.0 * 4095).astype(np.uint16)

    # Build DICOM
    file_meta = pydicom.Dataset()
    file_meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.1.1"  # Digital X-Ray
    file_meta.MediaStorageSOPInstanceUID = generate_uid()
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian

    ds = FileDataset(dst_path, {}, file_meta=file_meta, preamble=b"\x00" * 128)

    ds.PatientName = sample["patient_name"]
    ds.PatientID = sample["patient_id"]
    ds.PatientSex = sample["sex"]
    ds.PatientAge = sample["age"]
    ds.PatientBirthDate = ""

    ds.StudyDate = datetime.date.today().strftime("%Y%m%d")
    ds.StudyTime = "120000"
    ds.StudyDescription = sample["study_desc"]
    ds.StudyInstanceUID = generate_uid()
    ds.SeriesInstanceUID = generate_uid()
    ds.SOPInstanceUID = file_meta.MediaStorageSOPInstanceUID
    ds.SOPClassUID = file_meta.MediaStorageSOPClassUID
    ds.SeriesDescription = sample["series_desc"]
    ds.Modality = "DX"
    ds.InstitutionName = sample["institution"]
    ds.Manufacturer = "NLM/NIH Public Dataset"
    ds.BodyPartExamined = "CHEST"

    ds.Rows, ds.Columns = pixel_array.shape
    ds.BitsAllocated = 16
    ds.BitsStored = 12
    ds.HighBit = 11
    ds.PixelRepresentation = 0
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.RescaleIntercept = 0
    ds.RescaleSlope = 1
    ds.PixelSpacing = [0.175, 0.175]  # typical CR spacing in mm

    ds.PixelData = pixel_array.tobytes()
    ds.save_as(dst_path)
    print(f"  Created: {dst_path} ({ds.Rows}x{ds.Columns})")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(RAW_DIR, exist_ok=True)

    print("Converting real chest X-rays to DICOM format...")
    for sample in SAMPLES:
        png_to_dicom(sample)

    dcm_files = glob.glob(os.path.join(OUTPUT_DIR, "*.dcm"))
    print(f"\n{len(dcm_files)} DICOM files ready in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
