# RadFlow

A containerized DICOM inference microservice for automated chest X-ray pathology detection. Accepts standard DICOM files, runs them through a pretrained DenseNet121 pipeline, and returns structured clinical findings with confidence scores.

**Author:** Hitakshi Arora

---

## Quick Start

Requires [OrbStack](https://orbstack.dev) (or Docker Desktop) on macOS.

```bash
./start.sh
```

Opens automatically at [localhost:8501](http://localhost:8501). Three real NIH/NLM chest X-rays are included as one-click demos.

To stop: `docker compose down`

---

## Architecture

```mermaid
flowchart LR
    subgraph Client
        UI[Streamlit UI :8501]
    end

    subgraph Backend["FastAPI Backend :8000"]
        direction LR
        A[DICOM Parser<br/><i>pydicom</i>] --> B[Preprocessor<br/><i>torchxrayvision</i>]
        B --> C[DenseNet121<br/><i>Pretrained · CPU</i>]
        C --> D[Structured JSON<br/><i>Pydantic</i>]
    end

    UI -- "upload .dcm" --> A
    D -- "findings + metadata" --> UI

    style A fill:#1e3a5f,stroke:#38bdf8,color:#e2e8f0
    style B fill:#1e3a5f,stroke:#38bdf8,color:#e2e8f0
    style C fill:#1e3a5f,stroke:#818cf8,color:#e2e8f0
    style D fill:#1e3a5f,stroke:#38bdf8,color:#e2e8f0
    style UI fill:#0f172a,stroke:#c084fc,color:#e2e8f0
```

Each pipeline stage is an independent module with a clean interface — swap the model, change the preprocessor, or add a postprocessor without touching the rest.

---

## API

**`POST /api/v1/infer`** — Upload a DICOM, get pathology findings.

```json
{
  "request_id": "a1b2c3d4-...",
  "model_name": "DenseNet121-all (torchxrayvision)",
  "metadata": {
    "patient_id": "NLM-MC-0001",
    "modality": "DX",
    "study_description": "Chest PA — Normal screening",
    "rows": 1682,
    "columns": 2048
  },
  "findings": [
    { "label": "Atelectasis", "confidence": 0.56, "severity": "moderate" },
    { "label": "Infiltration", "confidence": 0.55, "severity": "moderate" },
    { "label": "Cardiomegaly", "confidence": 0.15, "severity": "normal" }
  ],
  "processing_time_ms": 282
}
```

**`GET /health`** — Model status, uptime, version.

**`GET /api/v1/samples`** — List available sample scans.

**`POST /api/v1/samples/{id}/infer`** — Run inference on a built-in sample.

Full interactive docs at [localhost:8000/docs](http://localhost:8000/docs).

---

## Project Structure

```
radflow/
├── app/
│   ├── main.py                  # FastAPI app, lifespan, CORS
│   ├── models/schemas.py        # Pydantic request/response models
│   ├── routers/infer.py         # /infer, /samples, /render endpoints
│   └── services/
│       ├── dicom_parser.py      # pydicom → pixel array + metadata
│       ├── preprocessor.py      # torchxrayvision preprocessing
│       └── inference.py         # DenseNet121 pretrained inference
├── frontend/
│   └── app.py                   # Streamlit dashboard
├── scripts/
│   └── generate_sample_dicom.py # PNG → DICOM conversion
├── start.sh                     # One-command bootstrap
├── docker-compose.yml
├── Dockerfile
└── README.md
```

---

## Design Decisions

| Decision | Rationale |
|---|---|
| **CPU-only PyTorch** | Portable ~2GB image. GPU is a deploy-time flag, not a code change. |
| **torchxrayvision pretrained weights** | Real DenseNet121 trained on CheXpert + NIH + MIMIC + PadChest — not random initialization. |
| **pydicom with modality LUT** | Proper Hounsfield unit conversion and MONOCHROME1/2 handling. |
| **Modular service pattern** | Parser, preprocessor, inference engine are independent — swap any without touching the rest. |
| **Structured JSON output** | Every response includes patient context, findings with severity, and timing. Ready for downstream systems. |

---

## Future Work

- **Triton Inference Server** — model versioning, dynamic batching, multi-model serving
- **ONNX / TensorRT** — export and optimize for 3–5x inference speedup
- **DICOM SEG output** — segmentation objects for direct PACS integration
- **Priority queuing** — Redis/RabbitMQ with STAT/Routine priority levels
- **Radiologist feedback loop** — store predictions + corrections for continuous improvement
- **Multi-model ensemble** — DenseNet + EfficientNet + ViT with aggregated predictions
- **HIPAA-compliant audit logging** — structured, de-identified audit trail

---

## Sample Data

The `start.sh` script downloads 3 de-identified clinical chest X-rays from [NIH/NLM public datasets](https://data.lhncbc.nlm.nih.gov/public/Tuberculosis-Chest-X-ray-Datasets/) (Montgomery County and Shenzhen Hospital collections). These are converted to DICOM format at Docker build time.

---

MIT License
