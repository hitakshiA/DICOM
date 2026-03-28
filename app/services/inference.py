import torch
import torchxrayvision as xrv
import numpy as np
from app.models.schemas import Finding
import logging

logger = logging.getLogger(__name__)

MODEL_VERSION = "0.1.0"


def _prob_to_severity(prob: float) -> str:
    """Map absolute probability to clinical severity."""
    if prob < 0.20:
        return "normal"
    elif prob < 0.40:
        return "mild"
    elif prob < 0.60:
        return "moderate"
    else:
        return "severe"


class InferenceEngine:
    """DenseNet121 chest X-ray classifier using torchxrayvision pretrained weights."""

    def __init__(self, device: str = "cpu"):
        self.device = torch.device(device)
        self.model = None
        self.model_name = "DenseNet121-all (torchxrayvision)"
        self.model_version = MODEL_VERSION
        self.op_thresholds = None

    def load_model(self):
        logger.info(f"Loading pretrained DenseNet121-all on {self.device}")
        self.model = xrv.models.DenseNet(weights="densenet121-res224-all")
        self.model = self.model.to(self.device)
        self.model.eval()

        # Operating thresholds from training — model considers finding
        # positive above these values
        self.op_thresholds = self.model.op_threshs
        self.pathology_labels = self.model.pathologies

        logger.info(f"Model loaded: {len(self.pathology_labels)} pathologies")
        logger.info(f"Labels: {self.pathology_labels}")
        logger.info(f"Op thresholds: {[f'{t:.4f}' for t in self.op_thresholds]}")

    @property
    def is_loaded(self) -> bool:
        return self.model is not None

    @torch.no_grad()
    def predict(self, tensor: torch.Tensor) -> list[Finding]:
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        tensor = tensor.to(self.device)
        output = self.model(tensor)
        values = output.cpu().numpy()[0]

        logger.info(f"Model output range: [{values.min():.4f}, {values.max():.4f}]")
        logger.info(f"Outputs: { {l: f'{v:.4f}' for l, v in zip(self.pathology_labels, values)} }")

        findings = []
        for label, prob, thresh in zip(self.pathology_labels, values, self.op_thresholds):
            prob_float = float(np.clip(prob, 0.0, 1.0))
            thresh_float = float(thresh)

            # Include findings above operating threshold, or anything notable
            if prob_float >= min(thresh_float, 0.05):
                severity = _prob_to_severity(prob_float)
                findings.append(Finding(
                    label=label,
                    confidence=round(prob_float, 4),
                    severity=severity,
                ))

        findings.sort(key=lambda f: f.confidence, reverse=True)
        return findings
