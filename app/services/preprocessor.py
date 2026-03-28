import numpy as np
import torch
import torchxrayvision as xrv
import logging

logger = logging.getLogger(__name__)


class Preprocessor:
    """Preprocessing pipeline using torchxrayvision's own transforms.

    This matches exactly how xrv models were trained:
    1. Normalize pixel range to [0, 255]
    2. xrv.datasets.normalize → maps to [-1024, 1024]
    3. XRayResizer → 224x224 with proper medical image resampling
    """

    def __init__(self):
        self.resizer = xrv.datasets.XRayResizer(224)

    def __call__(self, pixel_array: np.ndarray) -> torch.Tensor:
        # Handle multi-frame (take middle slice)
        if pixel_array.ndim == 3:
            mid = pixel_array.shape[0] // 2
            pixel_array = pixel_array[mid]

        img = pixel_array.astype(np.float32)

        # Step 1: Normalize to [0, 255]
        img_min, img_max = img.min(), img.max()
        if img_max > img_min:
            img = (img - img_min) / (img_max - img_min) * 255.0
        else:
            img = np.zeros_like(img)

        # Step 2: xrv normalize — maps [0, maxval] → [-1024, 1024]
        img = xrv.datasets.normalize(img, 255)

        # Step 3: Add channel dim for resizer — expects (1, H, W)
        img = img[np.newaxis, ...]

        # Step 4: Resize to 224x224 using xrv's resizer
        img = self.resizer(img)

        # Step 5: Convert to tensor — shape (1, 1, 224, 224)
        tensor = torch.from_numpy(img).unsqueeze(0).float()

        logger.info(f"Preprocessed: shape={tensor.shape}, range=[{tensor.min():.0f}, {tensor.max():.0f}]")
        return tensor
