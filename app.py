
import sys
import ast
import csv
import json
import zipfile

from pathlib import Path
from datetime import datetime
from collections import Counter

from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtGui import QPixmap, QImageReader, QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel,
    QPushButton, QVBoxLayout, QHBoxLayout,
    QGridLayout, QFrame, QFileDialog, QMessageBox,
    QStackedWidget, QComboBox, QProgressBar,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QDoubleSpinBox, QPlainTextEdit, QSizePolicy,
    QButtonGroup
)


# ==========================================================
# 1. APPLICATION CONFIGURATION
# ==========================================================

APP_NAME = "Crucifer Pest Identifier"
VERSION = "1.0.0"

# ROOT = Path(__file__).resolve().parent
#
# MODEL_PATH = ROOT / "06-08_crucifers_3_Crops_pest.onnx"
# ASSETS = ROOT / "assets"
# OUTPUTS = ROOT / "outputs"
# HISTORY_FILE = OUTPUTS / "history.csv"
#
# OUTPUTS.mkdir(exist_ok=True)

import os

# Locate application resources
if getattr(sys, "frozen", False):

    EXE_DIR = Path(sys.executable).resolve().parent

    if (EXE_DIR / "06-08_crucifers_3_Crops_pest.onnx").exists():
        ROOT = EXE_DIR
    else:
        ROOT = Path(__file__).resolve().parent

    OUTPUTS = (
        Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
        / "CruciferPestIdentifier"
        / "outputs"
    )

else:

    ROOT = Path(__file__).resolve().parent
    OUTPUTS = ROOT / "outputs"


MODEL_PATH = ROOT / "06-08_crucifers_3_Crops_pest.onnx"

ASSETS = ROOT / "assets"

HISTORY_FILE = OUTPUTS / "history.csv"

OUTPUTS.mkdir(parents=True, exist_ok=True)

IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}

CROPS = [
    ("Cabbage", "Brassica oleracea var. capitata", "cabbage.jpg"),
    ("Cauliflower", "Brassica oleracea var. botrytis", "cauliflower.jpg"),
    ("Mustard", "Brassica juncea", "mustard.jpg")
]

HISTORY_FIELDS = [
    "datetime", "crop", "source", "detections",
    "prediction", "confidence", "output"
]


# ==========================================================
# 2. APPLICATION THEME
# ==========================================================

STYLE = """
QMainWindow, QWidget#Content {
    background-color: #F2F6F3;
}

QWidget {
    font-family: 'Segoe UI';
    font-size: 13px;
    color: #243A2D;
}

QFrame#Sidebar {
    background-color: #153C2D;
    border: none;
}

QFrame#Sidebar QLabel {
    color: #E6F3E9;
}

QFrame#Card {
    background-color: white;
    border: 1px solid #DCE5DE;
    border-radius: 10px;
}

QFrame#Hero {
    background-color: #E2EEE0;
    border: 1px solid #CFDFCF;
    border-radius: 12px;
}

QLabel {
    background: transparent;
}

QLabel#Heading {
    font-size: 26px;
    font-weight: 700;
    color: #153C2D;
}

QLabel#Subheading {
    font-size: 12px;
    color: #68796D;
}

QLabel#CardTitle {
    font-size: 15px;
    font-weight: 600;
    color: #264B34;
}

QLabel#Metric {
    font-size: 25px;
    font-weight: 700;
    color: #176B35;
}

QLabel#Preview {
    background-color: #EDF4ED;
    border: 2px dashed #A1BBA5;
    border-radius: 8px;
    color: #56775D;
    font-size: 15px;
}

QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #CCD9CF;
    border-radius: 6px;
    padding: 10px 16px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #E5F1E7;
}

QPushButton#Primary {
    background-color: #18763C;
    color: white;
    border: none;
}

QPushButton#Primary:hover {
    background-color: #105D2E;
}

QPushButton#Nav {
    background-color: transparent;
    color: #E5F2E9;
    border: none;
    text-align: left;
    padding: 12px 15px;
    font-size: 14px;
}

QPushButton#Nav:hover {
    background-color: #285640;
}

QPushButton#Nav:checked {
    background-color: #35674C;
    color: white;
}

QPushButton:disabled {
    background-color: #DCE5DD;
    color: #8A998E;
}

QComboBox, QDoubleSpinBox, QPlainTextEdit {
    background-color: white;
    border: 1px solid #CBD9CE;
    border-radius: 6px;
    padding: 7px;
}

QProgressBar {
    border: none;
    background: #E2EBE3;
    border-radius: 5px;
    height: 12px;
    text-align: center;
}

QProgressBar::chunk {
    background: #238347;
    border-radius: 5px;
}

QTableWidget {
    background: white;
    alternate-background-color: #F3F7F3;
    border: 1px solid #DCE5DE;
    gridline-color: #E5EBE6;
}

QHeaderView::section {
    background-color: #E2EEE3;
    padding: 10px;
    border: none;
    font-weight: 600;
}

QStatusBar {
    background: #E5EEE7;
}
"""


# ==========================================================
# 3. GENERAL GUI UTILITIES
# ==========================================================

def make_label(text, style=None, wrap=False):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(wrap)

    if style:
        label.setObjectName(style)

    return label


def make_button(text, callback=None, primary=False):
    button = QPushButton(text)
    button.setCursor(Qt.CursorShape.PointingHandCursor)

    if primary:
        button.setObjectName("Primary")

    if callback:
        button.clicked.connect(callback)

    return button


def make_card(name="Card"):
    frame = QFrame()
    frame.setObjectName(name)

    layout = QVBoxLayout(frame)
    layout.setContentsMargins(16, 16, 16, 16)
    layout.setSpacing(12)

    return frame, layout


def read_history():
    if not HISTORY_FILE.exists():
        return []

    with open(HISTORY_FILE, "r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def append_history(record):
    new_file = (
        not HISTORY_FILE.exists()
        or HISTORY_FILE.stat().st_size == 0
    )

    with open(HISTORY_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=HISTORY_FIELDS)

        if new_file:
            writer.writeheader()

        writer.writerow(record)


# ==========================================================
# 4. IMAGE PREVIEW WITH DRAG-AND-DROP
# ==========================================================

class ImagePreview(QLabel):

    file_dropped = Signal(str)

    def __init__(self, placeholder="", height=250, drop=False):
        super().__init__(placeholder)

        self.placeholder = placeholder
        self.original_pixmap = None

        self.setObjectName("Preview")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.setMinimumHeight(height)

        self.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Expanding
        )

        self.setAcceptDrops(drop)

    def show_image(self, path):
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)

        image = reader.read()

        if image.isNull():
            return False

        self.original_pixmap = QPixmap.fromImage(image)
        self.refresh_image()

        return True

    def refresh_image(self):
        if self.original_pixmap is not None:
            scaled = self.original_pixmap.scaled(
                max(1, self.width() - 12),
                max(1, self.height() - 12),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

            self.setPixmap(scaled)

    def reset(self):
        self.original_pixmap = None
        self.clear()
        self.setText(self.placeholder)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh_image()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()

        if urls and urls[0].isLocalFile():
            self.file_dropped.emit(urls[0].toLocalFile())
            event.acceptProposedAction()


# ==========================================================
# 5. ONNX MODEL METADATA
# ==========================================================


# ==========================================================
# 5. CUSTOM ONNX MODEL CONFIGURATION
# TensorFlow-exported YOLOv5-style model
# ==========================================================

INPUT_WIDTH = 640
INPUT_HEIGHT = 640

EXPECTED_CLASSES = 21
EXPECTED_CANDIDATES = 25200

# Standard TensorFlow YOLOv5 exports use normalized xywh.
# Change to False only if original model documentation
# confirms that coordinates are already in pixels.
NORMALIZED_BOXES = True

MAX_DETECTIONS = 300


def inspect_model():

    import yaml

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            f"ONNX model not found:\n{MODEL_PATH}"
        )

    yaml_path = ROOT / "data.yaml"

    if not yaml_path.exists():

        raise FileNotFoundError(
            "data.yaml is missing.\n\n"
            "Please provide the original training class names "
            "for all 21 insect pest categories."
        )

    with open(yaml_path, "r", encoding="utf-8") as file:

        data = yaml.safe_load(file)

    if not isinstance(data, dict) or "names" not in data:

        raise ValueError(
            "data.yaml must contain a 'names' field."
        )

    raw_names = data["names"]

    if isinstance(raw_names, list):

        names = {
            index: str(name)
            for index, name in enumerate(raw_names)
        }

    elif isinstance(raw_names, dict):

        names = {
            int(key): str(value)
            for key, value in raw_names.items()
        }

    else:

        raise ValueError("Invalid class-name format in data.yaml.")

    if len(names) != EXPECTED_CLASSES:

        raise ValueError(
            f"Model expects {EXPECTED_CLASSES} classes, "
            f"but data.yaml contains {len(names)} classes."
        )

    if sorted(names.keys()) != list(range(EXPECTED_CLASSES)):

        raise ValueError(
            "Class IDs must be consecutive from 0 to 20."
        )

    if "nc" in data and int(data["nc"]) != EXPECTED_CLASSES:

        raise ValueError(
            "The nc value in data.yaml must be 21."
        )

    return {
        "names": names,
        "imgsz": (INPUT_HEIGHT, INPUT_WIDTH),
        "data_file": str(yaml_path),
        "metadata": {}
    }


# ==========================================================
# 6A. IMAGE PREPROCESSING
# ==========================================================

def preprocess_image(image):

    import cv2
    import numpy as np

    original_height, original_width = image.shape[:2]

    # Maintain original aspect ratio
    scale = min(
        INPUT_WIDTH / original_width,
        INPUT_HEIGHT / original_height
    )

    new_width = max(1, round(original_width * scale))
    new_height = max(1, round(original_height * scale))

    resized = cv2.resize(
        image,
        (new_width, new_height),
        interpolation=cv2.INTER_LINEAR
    )

    # Letterbox padding
    pad_width = INPUT_WIDTH - new_width
    pad_height = INPUT_HEIGHT - new_height

    left = pad_width // 2
    right = pad_width - left

    top = pad_height // 2
    bottom = pad_height - top

    padded = cv2.copyMakeBorder(
        resized,
        top,
        bottom,
        left,
        right,
        cv2.BORDER_CONSTANT,
        value=(114, 114, 114)
    )

    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(
        padded,
        cv2.COLOR_BGR2RGB
    )

    # Convert uint8 [0,255] to float32 [0,1]
    normalized = rgb_image.astype(np.float32) / 255.0

    # IMPORTANT:
    # TensorFlow expects NHWC, not NCHW
    #
    # HWC  = [640, 640, 3]
    # NHWC = [1, 640, 640, 3]

    input_tensor = np.expand_dims(
        normalized,
        axis=0
    )

    input_tensor = np.ascontiguousarray(
        input_tensor,
        dtype=np.float32
    )

    transform = {
        "scale_x": new_width / original_width,
        "scale_y": new_height / original_height,
        "left": left,
        "top": top,
        "original_width": original_width,
        "original_height": original_height
    }

    return input_tensor, transform


# ==========================================================
# 6B. CUSTOM YOLO POST-PROCESSING
# ==========================================================

def postprocess_detections(
    raw_output,
    transform,
    names,
    confidence_threshold=0.25,
    iou_threshold=0.45
):

    import cv2
    import numpy as np

    output = np.asarray(raw_output)

    expected_shape = (
        1,
        EXPECTED_CANDIDATES,
        5 + EXPECTED_CLASSES
    )

    if output.shape != expected_shape:

        raise ValueError(
            f"Unexpected model output: {output.shape}\n"
            f"Expected output: {expected_shape}"
        )

    # Remove batch dimension
    # [1, 25200, 26] -> [25200, 26]
    predictions = output[0]

    # Remove invalid numerical values
    predictions = predictions[
        np.isfinite(predictions).all(axis=1)
    ]

    if len(predictions) == 0:

        return []

    # First 4 columns: x, y, width, height
    # Column 4: objectness
    # Columns 5-25: class probabilities

    objectness = predictions[:, 4]
    class_probabilities = predictions[:, 5:]

    # Validate probability ranges
    if (
        np.min(predictions[:, 4:]) < -0.001
        or np.max(predictions[:, 4:]) > 1.001
    ):

        raise ValueError(
            "Model scores are outside the expected [0,1] range. "
            "The output decoding convention requires verification."
        )

    class_ids = np.argmax(
        class_probabilities,
        axis=1
    )

    class_scores = np.max(
        class_probabilities,
        axis=1
    )

    # Combined YOLOv5 confidence
    scores = objectness * class_scores

    # Confidence filtering
    keep = scores >= confidence_threshold

    boxes = predictions[keep, :4].copy()
    scores = scores[keep]
    class_ids = class_ids[keep]

    if len(boxes) == 0:

        return []

    # Convert normalized xywh to model-image pixels
    if NORMALIZED_BOXES:

        boxes[:, [0, 2]] *= INPUT_WIDTH
        boxes[:, [1, 3]] *= INPUT_HEIGHT

    # Remove invalid bounding boxes
    valid = (boxes[:, 2] > 0) & (boxes[:, 3] > 0)

    boxes = boxes[valid]
    scores = scores[valid]
    class_ids = class_ids[valid]

    if len(boxes) == 0:

        return []

    # Convert center-based xywh to top-left xywh
    # Required by OpenCV NMSBoxes
    nms_boxes = boxes.copy()

    nms_boxes[:, 0] = boxes[:, 0] - boxes[:, 2] / 2
    nms_boxes[:, 1] = boxes[:, 1] - boxes[:, 3] / 2

    # ------------------------------------------------------
    # CLASS-WISE NON-MAXIMUM SUPPRESSION
    # ------------------------------------------------------

    selected_indices = []

    for class_id in np.unique(class_ids):

        indices = np.where(
            class_ids == class_id
        )[0]

        class_boxes = nms_boxes[indices].tolist()
        class_confidences = scores[indices].tolist()

        kept = cv2.dnn.NMSBoxes(
            class_boxes,
            class_confidences,
            float(confidence_threshold),
            float(iou_threshold)
        )

        kept = np.asarray(
            kept,
            dtype=int
        ).reshape(-1)

        for index in kept:

            selected_indices.append(
                int(indices[index])
            )

    selected_indices.sort(
        key=lambda index: float(scores[index]),
        reverse=True
    )

    selected_indices = selected_indices[:MAX_DETECTIONS]

    # ------------------------------------------------------
    # RESTORE ORIGINAL IMAGE COORDINATES
    # ------------------------------------------------------

    scale_x = transform["scale_x"]
    scale_y = transform["scale_y"]

    left = transform["left"]
    top = transform["top"]

    original_width = transform["original_width"]
    original_height = transform["original_height"]

    detections = []

    for index in selected_indices:

        x, y, width, height = nms_boxes[index]

        # Undo letterbox padding and resizing
        x1 = (x - left) / scale_x
        y1 = (y - top) / scale_y

        x2 = (x + width - left) / scale_x
        y2 = (y + height - top) / scale_y

        # Clip bounding boxes to original image dimensions
        x1 = int(np.clip(round(x1), 0, original_width - 1))
        y1 = int(np.clip(round(y1), 0, original_height - 1))

        x2 = int(np.clip(round(x2), 0, original_width - 1))
        y2 = int(np.clip(round(y2), 0, original_height - 1))

        if x2 <= x1 or y2 <= y1:

            continue

        class_id = int(class_ids[index])
        confidence = float(scores[index])

        detections.append({
            "class_id": class_id,
            "pest": names[class_id],
            "confidence": round(confidence, 4),
            "bbox": [x1, y1, x2, y2]
        })

    return detections


# ==========================================================
# 6C. BOUNDING BOX VISUALIZATION
# ==========================================================

def draw_detections(image, detections):

    import cv2

    annotated = image.copy()

    image_height, image_width = annotated.shape[:2]

    colors = [
        (55, 180, 55),
        (0, 165, 255),
        (255, 140, 0),
        (180, 60, 180),
        (70, 180, 220),
        (50, 80, 230),
        (220, 150, 50)
    ]

    thickness = max(
        2,
        round(min(image_height, image_width) / 350)
    )

    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = max(0.5, thickness * 0.22)

    for item in detections:

        x1, y1, x2, y2 = item["bbox"]

        class_id = item["class_id"]

        color = colors[
            class_id % len(colors)
        ]

        label = (
            f"{item['pest']} "
            f"{item['confidence']:.2%}"
        )

        cv2.rectangle(
            annotated,
            (x1, y1),
            (x2, y2),
            color,
            thickness
        )

        (text_width, text_height), baseline = (
            cv2.getTextSize(
                label,
                font,
                font_scale,
                1
            )
        )

        text_x = min(
            x1,
            max(0, image_width - text_width - 8)
        )

        text_y = max(
            text_height + 8,
            y1
        )

        # Label background
        cv2.rectangle(
            annotated,
            (
                text_x,
                max(0, text_y - text_height - 8)
            ),
            (
                min(
                    text_x + text_width + 8,
                    image_width - 1
                ),
                min(
                    text_y + baseline,
                    image_height - 1
                )
            ),
            color,
            -1
        )

        # Label text
        cv2.putText(
            annotated,
            label,
            (text_x + 4, text_y - 4),
            font,
            font_scale,
            (255, 255, 255),
            1,
            cv2.LINE_AA
        )

    return annotated


# ==========================================================
# 6D. AI INFERENCE WORKER THREAD
# ==========================================================

class InferenceWorker(QThread):

    progress = Signal(int, str)
    result_ready = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        image_path,
        crop,
        confidence,
        iou
    ):

        super().__init__()

        self.image_path = image_path
        self.crop = crop
        self.confidence = confidence
        self.iou = iou

    def run(self):

        try:

            import cv2
            import numpy as np
            import onnxruntime as ort
            import time

            from PIL import Image, ImageOps

            start_time = time.perf_counter()

            # ------------------------------------------------
            # STEP 1. READ INPUT IMAGE
            # ------------------------------------------------

            self.progress.emit(
                10,
                "Reading input image..."
            )

            with Image.open(self.image_path) as image:

                image = ImageOps.exif_transpose(image)

                rgb_image = np.array(
                    image.convert("RGB")
                )

            bgr_image = cv2.cvtColor(
                rgb_image,
                cv2.COLOR_RGB2BGR
            )

            # ------------------------------------------------
            # STEP 2. LOAD MODEL AND CLASS NAMES
            # ------------------------------------------------

            self.progress.emit(
                25,
                "Loading ONNX model..."
            )

            info = inspect_model()
            names = info["names"]

            session_options = ort.SessionOptions()

            session_options.graph_optimization_level = (
                ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            )

            session = ort.InferenceSession(
                str(MODEL_PATH),
                sess_options=session_options,
                providers=["CPUExecutionProvider"]
            )

            input_info = session.get_inputs()[0]
            output_info = session.get_outputs()[0]

            input_name = input_info.name
            output_name = output_info.name

            print("\n" + "=" * 60)
            print("CRUCIFER PEST IDENTIFICATION")
            print("=" * 60)

            print("Model:", MODEL_PATH.name)
            print("Input name:", input_name)
            print("Input shape:", input_info.shape)
            print("Input datatype:", input_info.type)
            print("Output name:", output_name)
            print("Output shape:", output_info.shape)
            print("Number of classes:", len(names))
            print("Execution provider:", session.get_providers())

            # ------------------------------------------------
            # STEP 3. PREPROCESS IMAGE
            # ------------------------------------------------

            self.progress.emit(
                40,
                "Preprocessing image in NHWC format..."
            )

            input_tensor, transform = preprocess_image(
                bgr_image
            )

            print("Prepared input:", input_tensor.shape)
            print("Input datatype:", input_tensor.dtype)

            # ------------------------------------------------
            # STEP 4. RUN ONNX INFERENCE
            # ------------------------------------------------

            self.progress.emit(
                55,
                "Running ONNX inference..."
            )

            inference_start = time.perf_counter()

            outputs = session.run(
                [output_name],
                {
                    input_name: input_tensor
                }
            )

            inference_time = (
                time.perf_counter() - inference_start
            )

            raw_output = outputs[0]

            print("Actual output:", raw_output.shape)
            print(
                "Inference time:",
                round(inference_time, 3),
                "seconds"
            )

            # Diagnostic information
            print(
                "Bounding-box coordinate range:",
                float(np.nanmin(raw_output[..., :4])),
                float(np.nanmax(raw_output[..., :4]))
            )

            print(
                "Maximum objectness:",
                float(np.nanmax(raw_output[..., 4]))
            )

            # ------------------------------------------------
            # STEP 5. POST-PROCESS DETECTIONS
            # ------------------------------------------------

            self.progress.emit(
                75,
                "Applying confidence filtering and NMS..."
            )

            detections = postprocess_detections(
                raw_output=raw_output,
                transform=transform,
                names=names,
                confidence_threshold=self.confidence,
                iou_threshold=self.iou
            )

            print("Final detections:", len(detections))

            for index, item in enumerate(detections, 1):

                print(
                    f"{index}. "
                    f"{item['pest']} | "
                    f"Class ID: {item['class_id']} | "
                    f"Confidence: {item['confidence']:.2%} | "
                    f"Box: {item['bbox']}"
                )

            # ------------------------------------------------
            # STEP 6. DRAW BOUNDING BOXES
            # ------------------------------------------------

            annotated = draw_detections(
                bgr_image,
                detections
            )

            # ------------------------------------------------
            # STEP 7. SAVE OUTPUT
            # ------------------------------------------------

            self.progress.emit(
                90,
                "Saving identification result..."
            )

            now = datetime.now()

            file_id = now.strftime(
                "%Y%m%d_%H%M%S_%f"
            )

            output_path = OUTPUTS / (
                f"result_{file_id}.png"
            )

            json_path = OUTPUTS / (
                f"result_{file_id}.json"
            )

            output_rgb = cv2.cvtColor(
                annotated,
                cv2.COLOR_BGR2RGB
            )

            Image.fromarray(
                output_rgb
            ).save(output_path)

            counts = Counter(
                item["pest"]
                for item in detections
            )

            prediction = ", ".join(
                f"{name} ({count})"
                for name, count in counts.items()
            )

            if not prediction:

                prediction = "No pest detected"

            highest_confidence = (
                max(
                    item["confidence"]
                    for item in detections
                )
                if detections else None
            )

            total_time = (
                time.perf_counter() - start_time
            )

            record = {
                "datetime": now.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "crop": self.crop,
                "source": str(self.image_path),
                "detections": len(detections),
                "prediction": prediction,
                "confidence": (
                    f"{highest_confidence:.2%}"
                    if highest_confidence is not None
                    else "N/A"
                ),
                "output": str(output_path)
            }

            payload = {
                "record": record,
                "detections": detections,
                "model": MODEL_PATH.name,
                "model_classes": names,
                "inference_engine": "ONNX Runtime",
                "input_layout": "NHWC",
                "input_shape": list(input_tensor.shape),
                "output_shape": list(raw_output.shape),
                "confidence_threshold": self.confidence,
                "iou_threshold": self.iou,
                "normalized_boxes": NORMALIZED_BOXES,
                "inference_time_seconds": round(
                    inference_time, 4
                ),
                "total_processing_time_seconds": round(
                    total_time, 4
                ),
                "review_status": "Not reviewed"
            }

            with open(
                json_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    payload,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            append_history(record)

            payload["json_path"] = str(json_path)

            self.progress.emit(
                100,
                "Identification completed"
            )

            print("Output image:", output_path)
            print("Total processing time:", round(total_time, 3))
            print("=" * 60)

            self.result_ready.emit(payload)

        except Exception as error:

            import traceback

            traceback.print_exc()

            self.failed.emit(
                f"{type(error).__name__}: {error}"
            )


# ==========================================================
# 7. MAIN DESKTOP APPLICATION
# Keep your existing CruciferApp class below this section.
# ==========================================================

# ==========================================================
# 7. MAIN DESKTOP APPLICATION
# ==========================================================

class CruciferApp(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(f"{APP_NAME} v{VERSION}")
        self.resize(1350, 800)
        self.setMinimumSize(1050, 680)

        self.selected_image = None
        self.current_result = None
        self.worker = None
        self.model_verified = False

        self.setStyleSheet(STYLE)

        self.build_interface()

        self.show_page(0)

        self.statusBar().showMessage(
            "Ready | Local CPU inference"
        )

    # ------------------------------------------------------
    # MAIN LAYOUT AND SIDEBAR
    # ------------------------------------------------------

    def build_interface(self):

        central = QWidget()
        central.setObjectName("Content")

        self.setCentralWidget(central)

        main = QHBoxLayout(central)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)

        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 24, 14, 18)
        side.setSpacing(8)

        brand = make_label("Crucifer Pest\nIdentifier")

        brand.setStyleSheet(
            "font-size:23px; font-weight:700; color:white;"
        )

        side.addWidget(brand)

        side.addWidget(
            make_label("AI-powered pest identification", wrap=True)
        )

        side.addSpacing(30)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        self.nav_buttons = []

        menu_items = [
            "Home",
            "Identify Pest",
            "History",
            "Expert Review",
            "Knowledge Base",
            "Settings"
        ]

        for index, name in enumerate(menu_items):

            button = make_button(name)
            button.setObjectName("Nav")
            button.setCheckable(True)

            button.clicked.connect(
                lambda checked=False, i=index: self.show_page(i)
            )

            self.nav_group.addButton(button, index)
            self.nav_buttons.append(button)

            side.addWidget(button)

        side.addStretch()

        side.addWidget(
            make_label("Division of Entomology\nICAR-IARI", wrap=True)
        )

        side.addSpacing(12)

        side.addWidget(
            make_label(
                "In collaboration with\n"
                "Division of Computer Applications\nICAR-IASRI",
                wrap=True
            )
        )

        side.addSpacing(20)

        self.model_status = make_label(
            "Model file found"
            if MODEL_PATH.exists()
            else "Model file missing"
        )

        self.model_status.setStyleSheet(
            "color:#BCE8C4; font-weight:600;"
        )

        side.addWidget(self.model_status)
        side.addWidget(make_label(f"Version {VERSION}"))

        main.addWidget(sidebar)

        self.pages = QStackedWidget()

        self.pages.addWidget(self.create_home_page())
        self.pages.addWidget(self.create_identify_page())
        self.pages.addWidget(self.create_history_page())
        self.pages.addWidget(self.create_review_page())
        self.pages.addWidget(self.create_knowledge_page())
        self.pages.addWidget(self.create_settings_page())

        main.addWidget(self.pages, 1)

    def page_layout(self, heading, description):

        page = QWidget()
        page.setObjectName("Content")

        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        layout.addWidget(
            make_label(heading, "Heading")
        )

        layout.addWidget(
            make_label(description, "Subheading", True)
        )

        return page, layout

    def show_page(self, index):

        self.pages.setCurrentIndex(index)
        self.nav_buttons[index].setChecked(True)

        if index == 0:
            self.refresh_dashboard()

        if index == 2:
            self.refresh_history()

    # ------------------------------------------------------
    # HOME PAGE
    # ------------------------------------------------------

    def create_home_page(self):

        page, layout = self.page_layout(
            "AI-Powered Insect Pest Identification",
            "Division of Entomology, ICAR-IARI in collaboration "
            "with Division of Computer Applications, ICAR-IASRI"
        )

        hero, hero_layout = make_card("Hero")

        title = make_label(
            "Intelligent pest identification for crucifer crops"
        )

        title.setStyleSheet(
            "font-size:21px; font-weight:700; color:#153C2D;"
        )

        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_layout.addWidget(title)

        crop_row = QHBoxLayout()
        crop_row.setSpacing(18)

        for crop, scientific_name, filename in CROPS:

            crop_card, crop_layout = make_card()

            picture = ImagePreview(
                f"{crop}\nCrop photograph",
                height=140
            )

            if (ASSETS / filename).exists():
                picture.show_image(ASSETS / filename)

            crop_layout.addWidget(picture, 1)

            name_label = make_label(crop, "CardTitle")
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            scientific = make_label(
                scientific_name,
                "Subheading",
                True
            )

            scientific.setAlignment(Qt.AlignmentFlag.AlignCenter)

            crop_layout.addWidget(name_label)
            crop_layout.addWidget(scientific)

            crop_button = make_button(
                f"Identify {crop}",
                lambda checked=False, name=crop:
                    self.select_crop(name)
            )

            crop_layout.addWidget(crop_button)

            crop_row.addWidget(crop_card, 1)

        hero_layout.addLayout(crop_row, 1)

        upload = make_button(
            "Upload Image & Identify",
            self.open_identification,
            primary=True
        )

        upload.setMinimumHeight(48)

        hero_layout.addWidget(upload)

        layout.addWidget(hero, 1)

        metrics = QGridLayout()

        self.metric_labels = {}

        metric_values = [
            ("Supported crops", "3"),
            ("Inference model", "ONNX"),
            ("Images analysed", "0"),
            ("Processing mode", "Offline CPU")
        ]

        for index, (title, value) in enumerate(metric_values):

            card, card_layout = make_card()

            card_layout.addWidget(
                make_label(title, "CardTitle", True)
            )

            metric = make_label(value, "Metric", True)

            card_layout.addWidget(metric)

            self.metric_labels[title] = metric

            metrics.addWidget(card, 0, index)

        layout.addLayout(metrics)

        return page

    def refresh_dashboard(self):

        try:
            number = len(read_history())

            self.metric_labels["Images analysed"].setText(
                str(number)
            )

        except Exception as error:
            self.statusBar().showMessage(str(error))

    def select_crop(self, name):

        if self.is_busy():
            return

        self.crop_combo.setCurrentText(name)
        self.show_page(1)
        self.browse_image()

    def open_identification(self):

        self.show_page(1)
        self.browse_image()

    # ------------------------------------------------------
    # IDENTIFICATION PAGE
    # ------------------------------------------------------

    def create_identify_page(self):

        page, layout = self.page_layout(
            "Identify Pest",
            "Upload an image of an insect or crop sample "
            "for AI-assisted identification."
        )

        columns = QHBoxLayout()
        columns.setSpacing(18)

        # LEFT PANEL
        left, left_layout = make_card()

        left_layout.addWidget(
            make_label("Input Image", "CardTitle")
        )

        crop_row = QHBoxLayout()
        crop_row.addWidget(make_label("Crop host:"))

        self.crop_combo = QComboBox()

        self.crop_combo.addItems([
            "Unknown / Not specified",
            "Cabbage",
            "Cauliflower",
            "Mustard"
        ])

        crop_row.addWidget(self.crop_combo, 1)

        left_layout.addLayout(crop_row)

        self.input_preview = ImagePreview(
            "Drag & drop an image here\n\n"
            "JPG, JPEG, PNG, BMP, WEBP or TIFF",
            height=240,
            drop=True
        )

        self.input_preview.file_dropped.connect(
            self.load_image
        )

        left_layout.addWidget(self.input_preview, 1)

        self.filename_label = make_label(
            "No image selected",
            "Subheading",
            True
        )

        left_layout.addWidget(self.filename_label)

        self.browse_button = make_button(
            "Browse Files",
            self.browse_image
        )

        left_layout.addWidget(self.browse_button)

        left_layout.addWidget(
            make_label("Identification Progress", "CardTitle")
        )

        self.progress_label = make_label("Ready")

        left_layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)

        left_layout.addWidget(self.progress_bar)

        buttons = QHBoxLayout()

        self.run_button = make_button(
            "Run Identification",
            self.run_identification,
            primary=True
        )

        self.run_button.setEnabled(False)

        self.clear_button = make_button(
            "Clear",
            self.clear_identification
        )

        buttons.addWidget(self.run_button, 3)
        buttons.addWidget(self.clear_button, 1)

        left_layout.addLayout(buttons)

        # RIGHT PANEL
        right, right_layout = make_card()

        right_layout.addWidget(
            make_label("Identification Result", "CardTitle")
        )

        self.output_preview = ImagePreview(
            "Detection results will appear here",
            height=240
        )

        right_layout.addWidget(self.output_preview, 1)

        self.result_count = make_label(
            "No identification performed",
            "CardTitle"
        )

        right_layout.addWidget(self.result_count)

        self.result_details = QPlainTextEdit()
        self.result_details.setReadOnly(True)
        self.result_details.setMinimumHeight(125)
        self.result_details.setMaximumHeight(155)

        self.result_details.setPlainText(
            "Predicted pest: --\n"
            "Confidence score: --\n"
            "Crop host: --"
        )

        right_layout.addWidget(self.result_details)

        warning = make_label(
            "AI predictions require appropriate expert validation.",
            wrap=True
        )

        warning.setStyleSheet(
            "background:#FFF5D8; color:#715B23;"
            "padding:9px; border-radius:5px;"
        )

        right_layout.addWidget(warning)

        result_buttons = QHBoxLayout()

        self.save_button = make_button(
            "Save Result Image",
            self.save_result
        )

        self.review_button = make_button(
            "Export for Expert",
            self.export_review
        )

        self.save_button.setEnabled(False)
        self.review_button.setEnabled(False)

        result_buttons.addWidget(self.save_button)
        result_buttons.addWidget(self.review_button)

        right_layout.addLayout(result_buttons)

        columns.addWidget(left, 1)
        columns.addWidget(right, 1)

        layout.addLayout(columns, 1)

        return page

    # ------------------------------------------------------
    # IMAGE MANAGEMENT
    # ------------------------------------------------------

    def is_busy(self):

        return (
            self.worker is not None
            and self.worker.isRunning()
        )

    def browse_image(self):

        if self.is_busy():
            return

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select insect image",
            "",
            "Image Files (*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff)"
        )

        if filename:
            self.load_image(filename)

    def load_image(self, filename):

        if self.is_busy():
            return

        path = Path(filename)

        if not path.is_file() or path.suffix.lower() not in IMAGE_TYPES:

            QMessageBox.warning(
                self,
                "Invalid image",
                "Please select a supported image file."
            )

            return

        if not self.input_preview.show_image(path):

            QMessageBox.warning(
                self,
                "Image error",
                "Unable to open the selected image."
            )

            return

        self.selected_image = str(path.resolve())
        self.current_result = None

        self.filename_label.setText(path.name)

        self.output_preview.reset()

        self.result_count.setText("Awaiting identification")
        self.result_details.clear()

        self.progress_bar.setValue(0)
        self.progress_label.setText("Image loaded successfully")

        self.run_button.setEnabled(True)
        self.save_button.setEnabled(False)
        self.review_button.setEnabled(False)

        self.statusBar().showMessage(
            f"Selected image: {path.name}"
        )

    def clear_identification(self):

        if self.is_busy():
            return

        self.selected_image = None
        self.current_result = None

        self.input_preview.reset()
        self.output_preview.reset()

        self.filename_label.setText("No image selected")
        self.result_count.setText("No identification performed")
        self.result_details.clear()

        self.progress_bar.setValue(0)
        self.progress_label.setText("Ready")

        self.run_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.review_button.setEnabled(False)

    # ------------------------------------------------------
    # RUN AI IDENTIFICATION
    # ------------------------------------------------------

    def run_identification(self):

        if self.is_busy():
            return

        if not self.selected_image:

            QMessageBox.warning(
                self,
                "Image required",
                "Please select an image first."
            )

            return

        if not MODEL_PATH.exists():

            QMessageBox.critical(
                self,
                "Model missing",
                f"Place the following model in the project folder:\n\n"
                f"{MODEL_PATH.name}"
            )

            return

        self.current_result = None
        self.output_preview.reset()

        self.result_count.setText("Identification in progress")
        self.result_details.clear()

        self.run_button.setEnabled(False)
        self.browse_button.setEnabled(False)
        self.clear_button.setEnabled(False)
        self.crop_combo.setEnabled(False)
        self.save_button.setEnabled(False)
        self.review_button.setEnabled(False)

        self.progress_bar.setValue(0)

        self.worker = InferenceWorker(
            self.selected_image,
            self.crop_combo.currentText(),
            self.confidence_spin.value(),
            self.iou_spin.value()
        )

        self.worker.progress.connect(
            self.update_progress
        )

        self.worker.result_ready.connect(
            self.display_result
        )

        self.worker.failed.connect(
            self.inference_error
        )

        self.worker.finished.connect(
            self.inference_finished
        )

        self.worker.start()

    def update_progress(self, value, text):

        self.progress_bar.setValue(value)
        self.progress_label.setText(text)

        self.statusBar().showMessage(text)

    def display_result(self, payload):

        self.current_result = payload

        record = payload["record"]
        detections = payload["detections"]

        self.output_preview.show_image(
            record["output"]
        )

        self.result_count.setText(
            f"{len(detections)} detection(s) found"
        )

        lines = [
            f"Crop host: {record['crop']}",
            f"Predicted pest: {record['prediction']}",
            f"Highest confidence: {record['confidence']}",
            ""
        ]

        for index, item in enumerate(detections, 1):

            lines.append(
                f"{index}. {item['pest']} "
                f"| Confidence: {item['confidence']:.2%}"
            )

        if not detections:

            lines.append(
                "No detection above the selected threshold."
            )

            lines.append(
                "This does not establish that the crop is pest-free."
            )

        self.result_details.setPlainText(
            "\n".join(lines)
        )

        self.model_verified = True

        self.model_status.setText("Model: Active")
        self.progress_label.setText("Identification completed")

        self.display_classes(payload["model_classes"])

        self.statusBar().showMessage(
            "Identification completed | Result saved locally"
        )

    def inference_error(self, error):

        self.progress_bar.setValue(0)
        self.progress_label.setText("Identification failed")

        self.result_count.setText("Inference error")
        self.result_details.setPlainText(error)

        self.model_status.setText("Last inference failed")

        QMessageBox.critical(
            self,
            "Inference error",
            error
        )

    def inference_finished(self):

        self.browse_button.setEnabled(True)
        self.clear_button.setEnabled(True)
        self.crop_combo.setEnabled(True)

        self.run_button.setEnabled(
            self.selected_image is not None
        )

        self.save_button.setEnabled(
            self.current_result is not None
        )

        self.review_button.setEnabled(
            self.current_result is not None
        )

        worker = self.worker
        self.worker = None

        if worker is not None:
            worker.deleteLater()

    # ------------------------------------------------------
    # SAVE DETECTED IMAGE
    # ------------------------------------------------------

    def save_result(self):

        if not self.current_result:
            return

        import shutil

        source = Path(
            self.current_result["record"]["output"]
        )

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save identification result",
            source.name,
            "PNG Image (*.png)"
        )

        if filename:

            destination = Path(filename)

            if destination.suffix.lower() != ".png":
                destination = destination.with_suffix(".png")

            try:
                if source.resolve() != destination.resolve():
                    shutil.copyfile(source, destination)

                self.statusBar().showMessage(
                    f"Result saved: {destination}"
                )

            except Exception as error:
                QMessageBox.critical(
                    self, "Save error", str(error)
                )

    # ------------------------------------------------------
    # HISTORY PAGE
    # ------------------------------------------------------

    def create_history_page(self):

        page, layout = self.page_layout(
            "Identification History",
            "View previously analysed images and identification results."
        )

        self.history_table = QTableWidget()

        self.history_table.setColumnCount(6)

        self.history_table.setHorizontalHeaderLabels([
            "Date & Time",
            "Crop",
            "Predicted Pest",
            "Count",
            "Confidence",
            "Output Image"
        ])

        self.history_table.setAlternatingRowColors(True)

        self.history_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.history_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.history_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.history_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )

        self.history_table.cellDoubleClicked.connect(
            self.open_history_image
        )

        toolbar = QHBoxLayout()

        toolbar.addWidget(
            make_button("Refresh", self.refresh_history)
        )

        toolbar.addWidget(
            make_button("Open Output Folder", self.open_outputs)
        )

        toolbar.addStretch()

        layout.addLayout(toolbar)
        layout.addWidget(self.history_table, 1)

        layout.addWidget(
            make_label(
                "Double-click a record to open its saved detection image.",
                "Subheading"
            )
        )

        return page

    def refresh_history(self):

        try:
            records = list(reversed(read_history()))

            self.history_table.setRowCount(len(records))

            fields = [
                "datetime", "crop", "prediction",
                "detections", "confidence", "output"
            ]

            for row, record in enumerate(records):

                for column, field in enumerate(fields):

                    item = QTableWidgetItem(
                        str(record.get(field, ""))
                    )

                    self.history_table.setItem(
                        row, column, item
                    )

        except Exception as error:

            QMessageBox.warning(
                self, "History error", str(error)
            )

    def open_history_image(self, row, column):

        item = self.history_table.item(row, 5)

        if item:

            path = Path(item.text())

            if path.exists():

                QDesktopServices.openUrl(
                    QUrl.fromLocalFile(str(path.resolve()))
                )

            else:

                QMessageBox.warning(
                    self,
                    "File unavailable",
                    "The saved output image could not be located."
                )

    def open_outputs(self):

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(OUTPUTS))
        )

    # ------------------------------------------------------
    # EXPERT REVIEW PAGE
    # ------------------------------------------------------

    def create_review_page(self):

        page, layout = self.page_layout(
            "Expert Review",
            "Prepare identification results for domain-expert validation."
        )

        card, card_layout = make_card()

        card_layout.addWidget(
            make_label("Expert Validation Package", "CardTitle")
        )

        card_layout.addWidget(
            make_label(
                "The exported ZIP package contains:\n\n"
                "1. Original input image\n"
                "2. Annotated detection image\n"
                "3. Predicted pest classes\n"
                "4. Confidence scores and bounding boxes\n"
                "5. Model and inference settings\n\n"
                "The package can be shared manually with "
                "an entomology expert for confirmation.",
                wrap=True
            )
        )

        card_layout.addWidget(
            make_button(
                "Export Latest Identification",
                self.export_review,
                primary=True
            )
        )

        layout.addWidget(card)
        layout.addStretch()

        return page

    def export_review(self):

        if not self.current_result:

            QMessageBox.information(
                self,
                "Identification required",
                "Run an identification before exporting "
                "an expert review package."
            )

            return

        payload = self.current_result
        record = payload["record"]

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export expert review",
            "expert_review.zip",
            "ZIP Archive (*.zip)"
        )

        if not filename:
            return

        destination = Path(filename)

        if destination.suffix.lower() != ".zip":
            destination = destination.with_suffix(".zip")

        try:

            source = Path(record["source"])

            with zipfile.ZipFile(
                destination, "w", zipfile.ZIP_DEFLATED
            ) as archive:

                archive.write(
                    source,
                    f"original/{source.name}"
                )

                archive.write(
                    record["output"],
                    "annotated_result.png"
                )

                archive.write(
                    payload["json_path"],
                    "identification.json"
                )

            QMessageBox.information(
                self,
                "Export successful",
                f"Expert review package saved:\n{destination}\n\n"
                "No files have been transmitted online."
            )

        except Exception as error:

            QMessageBox.critical(
                self, "Export error", str(error)
            )

    # ------------------------------------------------------
    # KNOWLEDGE BASE PAGE
    # ------------------------------------------------------

    def create_knowledge_page(self):

        page, layout = self.page_layout(
            "Knowledge Base",
            "Explore the insect pest classes supported by the model."
        )

        toolbar = QHBoxLayout()

        toolbar.addWidget(
            make_button(
                "Load Model Classes",
                self.load_model_classes,
                primary=True
            )
        )

        toolbar.addStretch()

        layout.addLayout(toolbar)

        self.knowledge_text = QPlainTextEdit()
        self.knowledge_text.setReadOnly(True)

        self.knowledge_text.setPlainText(
            "Click 'Load Model Classes' to read the actual "
            "pest categories from the ONNX model.\n\n"
            "The class names will not be replaced with "
            "generic or assumed pest names."
        )

        layout.addWidget(self.knowledge_text, 1)

        return page

    def load_model_classes(self):

        if self.is_busy():
            return

        try:

            info = inspect_model()

            self.display_classes(info["names"])

        except Exception as error:

            QMessageBox.critical(
                self, "Model metadata error", str(error)
            )

    def display_classes(self, names):

        lines = [
            "MODEL CLASS DIRECTORY",
            "",
            f"Model: {MODEL_PATH.name}",
            f"Total classes: {len(names)}",
            "",
            "Supported identification classes:",
            ""
        ]

        for index, name in sorted(names.items()):

            lines.append(
                f"Class {index}: {name}"
            )

        self.knowledge_text.setPlainText(
            "\n".join(lines)
        )

    # ------------------------------------------------------
    # SETTINGS PAGE
    # ------------------------------------------------------

    def create_settings_page(self):

        page, layout = self.page_layout(
            "Settings",
            "Configure model inference and identification thresholds."
        )

        card, card_layout = make_card()

        card_layout.addWidget(
            make_label("Model Configuration", "CardTitle")
        )

        card_layout.addWidget(
            make_label(f"Model file:\n{MODEL_PATH}", wrap=True)
        )

        card_layout.addWidget(
            make_label("Inference device: CPU")
        )

        card_layout.addWidget(
            make_label(
                "Input resolution: Automatically read from ONNX model"
            )
        )

        grid = QGridLayout()
        grid.setSpacing(15)

        self.confidence_spin = QDoubleSpinBox()
        self.confidence_spin.setRange(0.01, 0.99)
        self.confidence_spin.setSingleStep(0.05)
        self.confidence_spin.setDecimals(2)
        self.confidence_spin.setValue(0.25)

        self.iou_spin = QDoubleSpinBox()
        self.iou_spin.setRange(0.01, 0.99)
        self.iou_spin.setSingleStep(0.05)
        self.iou_spin.setDecimals(2)
        self.iou_spin.setValue(0.45)

        grid.addWidget(
            make_label("Confidence threshold"), 0, 0
        )

        grid.addWidget(self.confidence_spin, 0, 1)

        grid.addWidget(
            make_label("NMS IoU threshold"), 1, 0
        )

        grid.addWidget(self.iou_spin, 1, 1)

        card_layout.addLayout(grid)

        card_layout.addWidget(
            make_label(
                "Threshold changes are applied during the next "
                "identification. They reset when the application restarts.",
                "Subheading",
                True
            )
        )

        card_layout.addWidget(
            make_button(
                "Restore Default Thresholds",
                self.reset_settings
            )
        )

        layout.addWidget(card)

        storage_card, storage_layout = make_card()

        storage_layout.addWidget(
            make_label("Local Storage", "CardTitle")
        )

        storage_layout.addWidget(
            make_label(str(OUTPUTS), wrap=True)
        )

        storage_layout.addWidget(
            make_button("Open Output Folder", self.open_outputs)
        )

        layout.addWidget(storage_card)
        layout.addStretch()

        return page

    def reset_settings(self):

        self.confidence_spin.setValue(0.25)
        self.iou_spin.setValue(0.45)

    # ------------------------------------------------------
    # APPLICATION CLOSE EVENT
    # ------------------------------------------------------

    def closeEvent(self, event):

        if self.is_busy():

            QMessageBox.information(
                self,
                "Identification in progress",
                "Please allow the current inference to finish "
                "before closing the application."
            )

            event.ignore()

        else:
            event.accept()


# ==========================================================
# 8. APPLICATION ENTRY POINT
# ==========================================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)

    window = CruciferApp()
    window.show()

    sys.exit(app.exec())
