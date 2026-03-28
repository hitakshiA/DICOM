import streamlit as st
import requests
import os
import base64
from io import BytesIO

API_URL = os.getenv("RADFLOW_API_URL", "http://backend:8000")

st.set_page_config(page_title="RadFlow", page_icon="🫁", layout="wide")

# ── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* Hide default streamlit padding */
.block-container { padding-top: 2rem; padding-bottom: 1rem; }

/* Hero header */
.hero {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
    border: 1px solid #1e3a5f;
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
}
.hero h1 {
    font-size: 2.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, #38bdf8, #818cf8, #c084fc);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0 0 0.25rem 0;
}
.hero p {
    color: #94a3b8;
    font-size: 1rem;
    margin: 0;
}
.hero .tagline {
    color: #64748b;
    font-size: 0.85rem;
    margin-top: 0.5rem;
}

/* Status pill */
.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 600;
}
.status-online { background: #064e3b; color: #34d399; }
.status-offline { background: #7f1d1d; color: #fca5a5; }

/* Cards */
.card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 1.25rem;
    margin-bottom: 1rem;
}
.card-title {
    font-size: 0.75rem;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 0.75rem;
}

/* Metric cards */
.metric-row {
    display: flex;
    gap: 12px;
    margin-bottom: 1rem;
}
.metric {
    flex: 1;
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 1rem;
    text-align: center;
}
.metric .value {
    font-size: 1.5rem;
    font-weight: 700;
    color: #f1f5f9;
}
.metric .label {
    font-size: 0.7rem;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-top: 2px;
}

/* Finding row */
.finding-row {
    display: flex;
    align-items: center;
    padding: 10px 14px;
    border-bottom: 1px solid #1e293b;
    gap: 12px;
}
.finding-row:last-child { border-bottom: none; }
.finding-name {
    flex: 0 0 200px;
    font-weight: 600;
    font-size: 0.88rem;
    color: #e2e8f0;
}
.finding-bar-container {
    flex: 1;
    height: 24px;
    background: #1e293b;
    border-radius: 6px;
    overflow: hidden;
    position: relative;
}
.finding-bar {
    height: 100%;
    border-radius: 6px;
    transition: width 0.5s ease;
}
.finding-conf {
    flex: 0 0 55px;
    text-align: right;
    font-weight: 700;
    font-size: 0.85rem;
    color: #e2e8f0;
}
.finding-sev {
    flex: 0 0 90px;
    text-align: center;
}

/* Severity badges */
.sev-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 6px;
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}
.sev-normal  { background: #064e3b; color: #6ee7b7; }
.sev-mild    { background: #422006; color: #fbbf24; }
.sev-moderate{ background: #7c2d12; color: #fb923c; }
.sev-severe  { background: #7f1d1d; color: #fca5a5; }

/* Bar colors */
.bar-normal  { background: linear-gradient(90deg, #059669, #34d399); }
.bar-mild    { background: linear-gradient(90deg, #d97706, #fbbf24); }
.bar-moderate{ background: linear-gradient(90deg, #ea580c, #fb923c); }
.bar-severe  { background: linear-gradient(90deg, #dc2626, #f87171); }

/* Patient info grid */
.info-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
}
.info-item .info-label {
    font-size: 0.68rem;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.info-item .info-value {
    font-size: 0.9rem;
    font-weight: 500;
    color: #e2e8f0;
    margin-top: 1px;
}

/* DICOM image container */
.dicom-image-container {
    background: #0f172a;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 8px;
    text-align: center;
}
.dicom-image-container img {
    border-radius: 8px;
    max-width: 100%;
}

/* Sample buttons */
.sample-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 12px;
    text-align: center;
    transition: all 0.2s;
}
.sample-card:hover {
    border-color: #38bdf8;
    background: #1e3a5f;
}

/* Pipeline steps */
.pipeline {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0;
    margin: 0.75rem 0;
}
.pipe-step {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 0.72rem;
    font-weight: 600;
    color: #94a3b8;
}
.pipe-step.active { border-color: #38bdf8; color: #38bdf8; }
.pipe-arrow { color: #475569; margin: 0 4px; font-size: 0.8rem; }

/* Footer */
.footer {
    text-align: center;
    color: #475569;
    font-size: 0.75rem;
    margin-top: 2rem;
    padding: 1rem;
    border-top: 1px solid #1e293b;
}
</style>
""", unsafe_allow_html=True)

# ── Helper functions ────────────────────────────────────────────────────────

def get_severity_class(severity: str) -> str:
    return severity.lower() if severity.lower() in ("normal", "mild", "moderate", "severe") else "normal"


def get_bar_width(confidence: float) -> int:
    return max(int(confidence * 100), 3)


def render_findings_html(findings: list) -> str:
    rows_html = ""
    for f in findings:
        sev = get_severity_class(f["severity"])
        width = get_bar_width(f["confidence"])
        rows_html += f"""
        <div class="finding-row">
            <div class="finding-name">{f['label']}</div>
            <div class="finding-bar-container">
                <div class="finding-bar bar-{sev}" style="width: {width}%"></div>
            </div>
            <div class="finding-conf">{f['confidence']:.0%}</div>
            <div class="finding-sev">
                <span class="sev-badge sev-{sev}">{f['severity'].upper()}</span>
            </div>
        </div>"""
    return f"""<div class="card" style="padding: 4px 0;">{rows_html}</div>"""


def render_patient_card(meta: dict) -> str:
    items = [
        ("Patient ID", meta.get("patient_id", "N/A")),
        ("Modality", meta.get("modality", "N/A")),
        ("Study Date", meta.get("study_date", "N/A")),
        ("Study", meta.get("study_description", "N/A")),
        ("Series", meta.get("series_description", "N/A")),
        ("Institution", meta.get("institution_name", "N/A")),
        ("Dimensions", f"{meta.get('rows', '?')} x {meta.get('columns', '?')} px"),
        ("SOP UID", (meta.get("sop_instance_uid", "N/A") or "N/A")[:30] + "..."),
    ]
    grid = ""
    for label, value in items:
        grid += f"""<div class="info-item"><div class="info-label">{label}</div><div class="info-value">{value}</div></div>"""
    return f"""<div class="card"><div class="card-title">Patient & Study Info</div><div class="info-grid">{grid}</div></div>"""


def render_metrics(result: dict) -> str:
    n = len(result["findings"])
    severe = sum(1 for f in result["findings"] if f["severity"].lower() == "severe")
    time_ms = result["processing_time_ms"]
    top = result["findings"][0]["label"] if result["findings"] else "—"
    return f"""
    <div class="metric-row">
        <div class="metric"><div class="value">{n}</div><div class="label">Findings</div></div>
        <div class="metric"><div class="value" style="color: {'#f87171' if severe > 0 else '#34d399'}">{severe}</div><div class="label">Severe</div></div>
        <div class="metric"><div class="value">{time_ms:.0f}<span style="font-size:0.8rem">ms</span></div><div class="label">Latency</div></div>
        <div class="metric"><div class="value" style="font-size:1rem">{top}</div><div class="label">Top Finding</div></div>
    </div>"""


def render_pipeline(active_step: int = -1) -> str:
    steps = ["DICOM Parse", "MONAI Preprocess", "DenseNet121 Inference", "Structured Output"]
    parts = []
    for i, s in enumerate(steps):
        cls = "pipe-step active" if i <= active_step else "pipe-step"
        parts.append(f'<span class="{cls}">{s}</span>')
        if i < len(steps) - 1:
            parts.append('<span class="pipe-arrow">→</span>')
    return f'<div class="pipeline">{"".join(parts)}</div>'


# ── Header ──────────────────────────────────────────────────────────────────

# Check backend status
backend_online = False
try:
    r = requests.get(f"{API_URL}/health", timeout=3)
    if r.status_code == 200:
        health = r.json()
        backend_online = health.get("model_loaded", False)
except Exception:
    pass

status_cls = "status-online" if backend_online else "status-offline"
status_dot = "●" if backend_online else "●"
status_text = "Model Ready" if backend_online else "Offline"

st.markdown(f"""
<div class="hero">
    <div style="display: flex; justify-content: space-between; align-items: flex-start;">
        <div>
            <h1>RadFlow</h1>
            <p>Chest X-ray Pathology Detection Pipeline</p>
            <p class="tagline">DenseNet121 · MONAI · FastAPI · Docker</p>
        </div>
        <div>
            <span class="status-pill {status_cls}">{status_dot} {status_text}</span>
        </div>
    </div>
    {render_pipeline(3 if backend_online else -1)}
</div>
""", unsafe_allow_html=True)

# ── Sample selection + Upload ───────────────────────────────────────────────

st.markdown("#### Try a Sample Scan")
sample_cols = st.columns(3)
samples = [
    ("normal_pa", "Normal PA", "Montgomery County", "Real NIH clinical X-ray"),
    ("shenzhen_normal", "Routine Exam", "Shenzhen Hospital", "Real NLM clinical X-ray"),
    ("shenzhen_findings", "Abnormal", "Shenzhen Hospital", "Real X-ray with findings"),
]

for i, (sample_id, title, subtitle, detail) in enumerate(samples):
    with sample_cols[i]:
        if st.button(f"▶  {title} — {subtitle}", key=f"s_{sample_id}", use_container_width=True):
            with st.spinner(""):
                try:
                    r = requests.post(f"{API_URL}/api/v1/samples/{sample_id}/infer", timeout=60)
                    if r.status_code == 200:
                        st.session_state["result"] = r.json()
                        st.session_state["sample_id"] = sample_id
                        st.session_state["uploaded_bytes"] = None
                except Exception as e:
                    st.error(str(e))

with st.expander("Or upload your own DICOM file"):
    uploaded_file = st.file_uploader("", type=["dcm", "dicom"], label_visibility="collapsed")
    if uploaded_file:
        if st.button("Run Inference", type="primary", use_container_width=True):
            with st.spinner("Running pipeline..."):
                try:
                    file_bytes = uploaded_file.getvalue()
                    files = {"file": (uploaded_file.name, file_bytes, "application/dicom")}
                    r = requests.post(f"{API_URL}/api/v1/infer", files=files, timeout=60)
                    if r.status_code == 200:
                        st.session_state["result"] = r.json()
                        st.session_state["sample_id"] = None
                        st.session_state["uploaded_bytes"] = file_bytes
                    else:
                        st.error(f"Error {r.status_code}: {r.text}")
                except Exception as e:
                    st.error(str(e))

# ── Results ─────────────────────────────────────────────────────────────────

if "result" in st.session_state:
    result = st.session_state["result"]
    meta = result["metadata"]

    st.markdown("---")

    # Metrics bar
    st.markdown(render_metrics(result), unsafe_allow_html=True)

    # Main content: image + findings
    img_col, findings_col = st.columns([1, 2])

    with img_col:
        # Fetch and display the DICOM image
        img_data = None
        try:
            if st.session_state.get("sample_id"):
                r = requests.get(f"{API_URL}/api/v1/samples/{st.session_state['sample_id']}/image", timeout=10)
                if r.status_code == 200:
                    img_data = r.content
            elif st.session_state.get("uploaded_bytes"):
                r = requests.post(
                    f"{API_URL}/api/v1/render",
                    files={"file": ("upload.dcm", st.session_state["uploaded_bytes"], "application/dicom")},
                    timeout=10,
                )
                if r.status_code == 200:
                    img_data = r.content
        except Exception:
            pass

        if img_data:
            b64 = base64.b64encode(img_data).decode()
            st.markdown(f"""
            <div class="dicom-image-container">
                <img src="data:image/png;base64,{b64}" alt="DICOM scan" />
            </div>
            """, unsafe_allow_html=True)

        # Patient info card below image
        st.markdown(render_patient_card(meta), unsafe_allow_html=True)

        # Model info card
        st.markdown(f"""
        <div class="card">
            <div class="card-title">Model Info</div>
            <div class="info-grid">
                <div class="info-item"><div class="info-label">Model</div><div class="info-value">{result['model_name']}</div></div>
                <div class="info-item"><div class="info-label">Version</div><div class="info-value">v{result['model_version']}</div></div>
                <div class="info-item"><div class="info-label">Request ID</div><div class="info-value" style="font-size:0.72rem">{result['request_id'][:18]}...</div></div>
                <div class="info-item"><div class="info-label">Timestamp</div><div class="info-value" style="font-size:0.78rem">{result['timestamp'][:19]}Z</div></div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with findings_col:
        st.markdown('<div class="card-title" style="margin-bottom:0.5rem">PATHOLOGY FINDINGS</div>', unsafe_allow_html=True)
        st.markdown(render_findings_html(result["findings"]), unsafe_allow_html=True)

# ── Footer ──────────────────────────────────────────────────────────────────

st.markdown("""
<div class="footer">
    RadFlow v0.1.0 · DenseNet121 with randomly initialized weights (demo) · In production, load fine-tuned CheXpert weights<br/>
    Built with FastAPI · PyTorch · MONAI · Streamlit · Docker
</div>
""", unsafe_allow_html=True)
