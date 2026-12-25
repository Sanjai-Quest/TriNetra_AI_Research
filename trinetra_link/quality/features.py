from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import numpy as np


def compute_laplacian_variance_kotlin(grayscale: np.ndarray) -> float:
    """
    Exact mathematical reproduction of Kotlin OpenCVProcessor.computeKotlinLaplacianVariance.
    Kernel: [[0, 1, 0], [1, -4, 1], [0, 1, 0]]
    Formula:
        lValue = top + bottom + left + right - 4 * center
        mean = sum(lValue) / N
        rawVariance = sum((lValue - mean)^2) / N
        return clip(rawVariance / 2500.0, 0.05, 0.95)
    """
    if grayscale.ndim != 2:
        raise ValueError("Grayscale array must be 2D")
    h, w = grayscale.shape
    if h <= 2 or w <= 2:
        return 0.25

    # Center, top, bottom, left, right slices
    center = grayscale[1:-1, 1:-1].astype(np.float64)
    top = grayscale[0:-2, 1:-1].astype(np.float64)
    bottom = grayscale[2:, 1:-1].astype(np.float64)
    left = grayscale[1:-1, 0:-2].astype(np.float64)
    right = grayscale[1:-1, 2:].astype(np.float64)

    l_values = top + bottom + left + right - 4.0 * center
    raw_variance = float(np.var(l_values))
    normalized = raw_variance / 2500.0
    return float(np.clip(normalized, 0.05, 0.95))


def compute_image_quality_features(
    image_bgr: np.ndarray,
    exif_exposure: Optional[float] = None,
) -> Dict[str, float]:
    """Compute photographic quality features without inspecting parcel state."""
    import cv2

    h, w = image_bgr.shape[:2]
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)

    mean_luminance = float(np.mean(gray))
    laplacian_var = compute_laplacian_variance_kotlin(gray)

    # Specular highlights: high Value (V > 240) and low Saturation (S < 30)
    specular_mask = (hsv[:, :, 2] > 240) & (hsv[:, :, 1] < 30)
    specular_fraction = float(np.count_nonzero(specular_mask) / (h * w))

    # Lux proxy from exposure if present
    lux_proxy = 1.0
    if exif_exposure is not None and exif_exposure > 0:
        # Relative brightness index proxy: mean luminance / exposure_time
        lux_proxy = float(np.clip(mean_luminance / (exif_exposure * 1000.0), 0.1, 10.0))

    return {
        "width": float(w),
        "height": float(h),
        "mean_luminance": mean_luminance,
        "laplacian_variance": laplacian_var,
        "specular_fraction": specular_fraction,
        "lux_proxy": lux_proxy,
    }


def resolution_score(w: int, h: int, img_cfg: Dict[str, Any]) -> float:
    """1.0 at or above the minimum resolution, else the shortfall ratio."""
    min_w, min_h = img_cfg.get("min_width", 640), img_cfg.get("min_height", 480)
    return 1.0 if (w >= min_w and h >= min_h) else min(w / min_w, h / min_h)


def score_photo(feats: Dict[str, float], res_score: float, img_cfg: Dict[str, Any], side: str = "") -> Dict[str, Any]:
    """Score one photo on brightness, sharpness and glare. The quality gate and the capture-time
    retake check both use this function, so an operator sees the same rule that the verdict uses.

    Returns score in [0, 1], the per-factor scores, the gate's technical reasons, and plain-language
    issues with what to do about each.
    """
    reasons: List[str] = []
    issues: List[Dict[str, str]] = []
    lum = feats["mean_luminance"]
    min_l, max_l = img_cfg.get("min_luminance", 30.0), img_cfg.get("max_luminance", 240.0)
    if lum < min_l:
        lum_score = max(0.0, lum / min_l)
        reasons.append(f"Image '{side}' underexposed / dark (lum={lum:.1f})")
        issues.append({"code": "dark", "message": "Photo too dark", "fix": "Turn on more light or move closer to a light source, then retake."})
    elif lum > max_l:
        lum_score = max(0.0, (255.0 - lum) / (255.0 - max_l))
        reasons.append(f"Image '{side}' overexposed (lum={lum:.1f})")
        issues.append({"code": "bright", "message": "Photo too bright", "fix": "Move away from direct light, then retake."})
    else:
        lum_score = 1.0

    lap_var = feats["laplacian_variance"]
    min_lap = img_cfg.get("min_laplacian_variance", 0.10)
    if lap_var < min_lap:
        sharp_score = max(0.0, lap_var / min_lap)
        reasons.append(f"Image '{side}' blurry / out of focus (lap_var={lap_var:.3f})")
        issues.append({"code": "blur", "message": "Photo blurry", "fix": "Hold the phone still and let it focus, then retake."})
    else:
        sharp_score = 1.0

    spec = feats["specular_fraction"]
    max_spec = img_cfg.get("max_specular_fraction", 0.15)
    if spec > max_spec:
        spec_score = max(0.0, 1.0 - (spec - max_spec) / (1.0 - max_spec))
        reasons.append(f"Image '{side}' high specular glare ({spec * 100:.1f}%)")
        issues.append({"code": "glare", "message": "Glare on the photo", "fix": "Tilt the phone or the box so the light does not reflect, then retake."})
    else:
        spec_score = 1.0

    if res_score < 1.0:
        issues.append({"code": "resolution", "message": "Photo resolution too low", "fix": "Use the main camera at full resolution, then retake."})

    return {
        "score": res_score * lum_score * sharp_score * spec_score,
        "res_score": res_score, "lum_score": lum_score, "sharp_score": sharp_score, "spec_score": spec_score,
        "luminance": lum, "laplacian_variance": lap_var, "specular_fraction": spec,
        "reasons": reasons, "issues": issues,
    }


def evaluate_scale_readings(
    weights_g: List[float],
    scale_status: str,
    min_readings: int = 3,
    min_weight_g: float = 1.0,
    max_spread_g: Optional[float] = None,
    scale_sigma: Optional[float] = None,
    allowed_statuses: Optional[List[str]] = None,
    min_readings_auto: int = 1,
) -> Tuple[float, List[str]]:
    """Evaluate scale readings: status, count, floor, and the 4*sigma spread rule.

    An automatic scale (status OK or SETTLED, e.g. the dimension-weight scanner on a hub's sorting line)
    reports one settled reading, so ``min_readings_auto`` applies. A reading typed off a display
    (status MANUAL) needs ``min_readings`` repeated weighings. A checkpoint with no scale (NOT_WEIGHED,
    the doorstep) has no weight evidence and nothing to flag.
    """
    reasons: List[str] = []
    if allowed_statuses is None:
        allowed_statuses = ["OK", "MANUAL", "SETTLED"]

    status_upper = scale_status.upper().strip()
    if status_upper == "NOT_WEIGHED" and not weights_g:
        return 0.0, reasons

    # Status check
    if status_upper not in allowed_statuses:
        reasons.append(f"Scale status '{scale_status}' is unpermitted/unsettled")
        return 0.0, reasons

    # Reading count check
    need = min_readings_auto if status_upper in ("OK", "SETTLED") else min_readings
    if len(weights_g) < need:
        reasons.append(f"Expected >= {need} repeated weighings, got {len(weights_g)}")
        return 0.0, reasons

    # Zero or negative reading check
    min_reading = min(weights_g)
    if min_reading < min_weight_g:
        reasons.append(f"Minimum reading {min_reading:.2f}g is below floor {min_weight_g:.2f}g")
        return 0.0, reasons

    # Spread threshold: use scale's sigma (unstable if spread > 4 * sigma), not a fixed 2 g
    if scale_sigma is not None and scale_sigma > 0:
        spread_threshold = 4.0 * scale_sigma
    elif max_spread_g is not None:
        spread_threshold = max_spread_g
    else:
        spread_threshold = 4.0 * 1.0  # default sigma = 1.0 g -> 4.0 g

    spread = max(weights_g) - min(weights_g)
    if spread > spread_threshold:
        spread_score = max(0.0, 1.0 - (spread - spread_threshold) / spread_threshold)
        reasons.append(f"Scale spread {spread:.2f}g exceeds threshold {spread_threshold:.2f}g (4*sigma)")
        return spread_score, reasons

    return 1.0, reasons


def evaluate_temporal_order(
    current_ts: datetime,
    prev_ts: Optional[datetime],
    calibration_date_str: Optional[str] = None,
    max_cal_age_days: int = 365,
) -> Tuple[float, List[str]]:
    """Evaluate timestamp chronological order and calibration age."""
    reasons: List[str] = []
    score = 1.0

    if prev_ts is not None:
        if current_ts <= prev_ts:
            reasons.append(f"Checkpoint timestamp {current_ts} is not strictly after previous {prev_ts}")
            return 0.0, reasons

    if calibration_date_str:
        try:
            cal_date = datetime.strptime(calibration_date_str.strip(), "%Y-%m-%d").replace(tzinfo=timezone.utc)
            # Compare with current_ts (make timezone-aware if needed)
            ref_ts = current_ts if current_ts.tzinfo else current_ts.replace(tzinfo=timezone.utc)
            age_days = (ref_ts - cal_date).days
            if age_days > max_cal_age_days:
                reasons.append(f"Scale calibration age ({age_days} days) exceeds limit ({max_cal_age_days} days)")
                score = max(0.0, 1.0 - (age_days - max_cal_age_days) / max_cal_age_days)
            elif age_days < 0:
                reasons.append("Scale calibration date is in the future")
                score = 0.5
        except Exception:
            reasons.append(f"Malformed calibration date '{calibration_date_str}'")
            score = 0.5

    return score, reasons
