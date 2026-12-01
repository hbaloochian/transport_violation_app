from __future__ import annotations
from pathlib import Path

class PlateRecognizer:
    """
    ONNX integration boundary.
    Connect the detector/OCR model from the selected GitHub project here.
    The model's tensor names, shape, preprocessing and class map must be verified.
    """
    def __init__(self, model_dir: str = "assets/models"):
        self.model_dir = Path(model_dir)

    def recognize(self, image_bytes: bytes) -> dict:
        models = list(self.model_dir.glob("*.onnx"))
        if not models:
            raise RuntimeError("مدل ONNX نصب نشده است؛ فایل‌های مجاز مدل را در assets/models قرار دهید.")
        raise NotImplementedError(
            "مدل پیدا شد، اما پیش‌پردازش و نگاشت خروجی آن باید مطابق نسخه دقیق مدل تکمیل شود."
        )
