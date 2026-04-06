"""
Vehicle detection using YOLOv8 nano (CPU-friendly).
COCO vehicle classes: car(2), motorcycle(3), bus(5), truck(7)
"""
from ultralytics import YOLO
import cv2
import numpy as np
from PIL import Image
import io
import base64
from app.core.config import settings

# COCO class IDs for vehicles
VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
COLORS = {2: (0, 255, 0), 3: (255, 165, 0), 5: (0, 0, 255), 7: (128, 0, 128)}

_model = None


def _get_model() -> YOLO:
    global _model
    if _model is None:
        try:
            _model = YOLO("yolov8n.pt")
        except Exception as e:
            raise FileNotFoundError(f"Vehicle detection model unavailable: {e}")
    return _model


def _load_image(image_bytes: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    w, h = img.size
    if max(w, h) > settings.MAX_IMAGE_SIZE:
        scale = settings.MAX_IMAGE_SIZE / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def detect(image_bytes: bytes) -> dict:
    img = _load_image(image_bytes)
    model = _get_model()
    results = model(img, verbose=False)[0]

    counts = {"car": 0, "motorcycle": 0, "bus": 0, "truck": 0}
    annotated = img.copy()

    for box in results.boxes:
        cls_id = int(box.cls[0])
        if cls_id not in VEHICLE_CLASSES:
            continue
        label = VEHICLE_CLASSES[cls_id]
        counts[label] += 1
        conf = float(box.conf[0])
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        color = COLORS[cls_id]
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            annotated,
            f"{label} {conf:.2f}",
            (x1, y1 - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2,
        )

    _, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return {
        "counts": counts,
        "total": sum(counts.values()),
        "annotated_image": base64.b64encode(buf).decode("utf-8"),
        "image_width": img.shape[1],
        "image_height": img.shape[0],
    }
