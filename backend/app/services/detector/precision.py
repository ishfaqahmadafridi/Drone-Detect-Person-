"""Half-precision (FP16) arguments for YOLO inference: about 2.5x faster for the aerial model on CUDA."""
from app.core import config


def _library_uses_quantize() -> bool:
    """Newer ultralytics replaced the `half` flag with `quantize`; use whichever this install knows."""
    try:
        from ultralytics.cfg import DEFAULT_CFG_DICT
        return "quantize" in DEFAULT_CFG_DICT
    except Exception:
        return False


_USE_QUANTIZE = _library_uses_quantize()


def precision_kwargs(device) -> dict:
    """FP16 only on a CUDA device and only when enabled; otherwise keep the library default."""
    if not config.DETECTION_HALF_PRECISION or not str(device).lower().startswith("cuda"):
        return {}
    return {"quantize": "fp16"} if _USE_QUANTIZE else {"half": True}
