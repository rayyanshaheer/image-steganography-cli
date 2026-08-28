"""Steganography quality and steganalysis metrics.

Calculates Capacity, Mean Squared Error (MSE), and Peak Signal-to-Noise Ratio (PSNR)
to evaluate the imperceptibility of hidden data.
"""

import math
from typing import Dict, Any, Tuple
import numpy as np
from PIL import Image
from .core import calculate_image_capacity


def compute_metrics(cover_image_path: str, stego_image_path: str) -> Dict[str, Any]:
    """Compares the original cover image and stego-image, returning MSE, PSNR, and difference stats.

    Args:
        cover_image_path: Path to original cover image.
        stego_image_path: Path to stego image.

    Returns:
        Dict[str, Any]: Detailed comparison metrics.

    Raises:
        ValueError: If images have mismatched dimensions.
    """
    with Image.open(cover_image_path) as img1, Image.open(stego_image_path) as img2:
        if img1.size != img2.size:
            raise ValueError(
                f"Image dimensions do not match: Cover={img1.size} vs Stego={img2.size}"
            )

        # Convert both to RGB arrays
        arr1 = np.array(img1.convert("RGB"), dtype=np.float64)
        arr2 = np.array(img2.convert("RGB"), dtype=np.float64)

    # Compute overall MSE
    diff = arr1 - arr2
    squared_diff = np.square(diff)
    mse = float(np.mean(squared_diff))

    # Channel-wise MSE
    mse_r = float(np.mean(squared_diff[:, :, 0]))
    mse_g = float(np.mean(squared_diff[:, :, 1]))
    mse_b = float(np.mean(squared_diff[:, :, 2]))

    # Compute PSNR
    if mse == 0.0:
        psnr = float("inf")
    else:
        max_pixel_val = 255.0
        psnr = float(10.0 * math.log10((max_pixel_val ** 2) / mse))

    # Pixel difference counts
    pixel_diff_mask = np.any(diff != 0, axis=2)
    changed_pixels = int(np.sum(pixel_diff_mask))
    total_pixels = int(arr1.shape[0] * arr1.shape[1])
    changed_pct = (changed_pixels / total_pixels) * 100.0

    return {
        "dimensions": f"{int(arr1.shape[1])}x{int(arr1.shape[0])}",
        "total_pixels": total_pixels,
        "changed_pixels": changed_pixels,
        "changed_percentage": round(changed_pct, 4),
        "mse": round(mse, 6),
        "mse_channels": {
            "red": round(mse_r, 6),
            "green": round(mse_g, 6),
            "blue": round(mse_b, 6),
        },
        "psnr_db": round(psnr, 2) if psnr != float("inf") else "Infinity (Identical)",
        "imperceptibility": "Excellent (PSNR > 50 dB)" if (psnr == float("inf") or psnr >= 50.0) else "Degraded (PSNR < 50 dB)",
    }


def analyze_capacity(image_path: str) -> Dict[str, Any]:
    """Inspects an image file and returns capacity statistics."""
    with Image.open(image_path) as img:
        cap = calculate_image_capacity(img)
        cap["filename"] = image_path
        cap["format"] = img.format
        cap["mode"] = img.mode
        cap["max_payload_kb"] = round(cap["max_payload_bytes"] / 1024, 2)
        return cap
