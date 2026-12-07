
# Crucifer Pest Identifier v1.0

## AI-Powered Insect Pest Identification for Crucifer Crops

![Version](https://img.shields.io/badge/version-1.0.0--beta-green)
![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/language-Python-blue)
![Inference](https://img.shields.io/badge/inference-ONNX%20Runtime-orange)

## Overview

Crucifer Pest Identifier is a standalone artificial intelligence
enabled desktop application developed for automated image-based
identification of insect pests associated with crucifer crops.

The application integrates a trained deep learning-based object
detection model with a user-friendly graphical interface to
facilitate insect pest identification, localization, confidence
scoring and identification record management.

The software operates locally using ONNX Runtime and does not
require an active internet connection during inference.

## Institutional Collaboration

Division of Entomology,
ICAR-Indian Agricultural Research Institute,
New Delhi, India.

In collaboration with:

Division of Computer Applications,
ICAR-Indian Agricultural Statistics Research Institute,
New Delhi, India.

## Supported Crops

- Cabbage (Brassica oleracea var. capitata)
- Cauliflower (Brassica oleracea var. botrytis)
- Mustard (Brassica juncea)

## Key Features

- Standalone desktop-based graphical user interface
- Image-based identification of 21 insect pest classes
- Drag-and-drop image uploading
- Deep learning-based object detection
- Bounding-box visualization
- Detection confidence scoring
- Adjustable confidence and IoU thresholds
- Multiple insect detection
- Identification history management
- Annotated image export
- JSON-based detection records
- Expert review package generation
- Offline CPU-based inference

## Software Architecture

The application comprises the following functional components:

1. Graphical User Interface
2. Image Acquisition Module
3. Image Preprocessing Module
4. ONNX Inference Engine
5. Detection Post-processing Module
6. Result Visualization Module
7. Identification History Module
8. Expert Review Module
9. Model Class Directory
10. Configuration Management Module

## Model Specifications

| Parameter | Specification |
|---|---|
| Architecture | YOLOv5-style object detection |
| Model format | ONNX |
| Model converter | tf2onnx 1.13.0 |
| Input resolution | 640 x 640 pixels |
| Input layout | NHWC |
| Input data type | Float32 |
| Input tensor | 1 x 640 x 640 x 3 |
| Output tensor | 1 x 25200 x 26 |
| Number of classes | 21 |
| Inference engine | ONNX Runtime |
| Execution provider | CPUExecutionProvider |

The model class names and corresponding class identifiers
are provided in the data.yaml configuration file.

## Working Principle

The input image undergoes aspect ratio-preserving letterbox
resizing, RGB conversion and intensity normalization.

The preprocessed image is supplied to the ONNX model for
object detection. The predicted bounding boxes are processed
using confidence filtering and class-wise Non-Maximum
Suppression (NMS).

The retained detections are mapped to their corresponding
insect pest classes and visualized on the original image.

## Installation

### Option 1: Windows executable

1. Navigate to the Releases section of this repository.
2. Download the Windows application package.
3. Extract the ZIP file, if applicable.
4. Double-click CruciferPestIdentifier.exe.

Python installation is not required for the packaged
Windows application.

### Option 2: Run from source code

Install a compatible version of Python.

Clone or download this repository.

Create a virtual environment:

    python -m venv venv

Activate the environment on Windows:

    venv\Scripts\activate

Install the required dependencies:

    python -m pip install -r requirements.txt

If the ONNX model is distributed separately, download it
from the corresponding GitHub release and place it in
the same directory as app.py.

Launch the application:

    python app.py

## User Guide

1. Launch the application.
2. Navigate to the Identify Pest module.
3. Select the corresponding crop.
4. Upload an insect image.
5. Click Run Identification.
6. View the predicted insect pest classes.
7. Examine the bounding boxes and confidence scores.
8. Save the annotated identification result.
9. Export the expert review package, if required.

## Default Inference Settings

- Confidence threshold: 0.25
- NMS IoU threshold: 0.45
- Execution device: CPU
- Input resolution: 640 x 640 pixels

The confidence and IoU thresholds can be modified
through the Settings module.

## Screenshots

### Home Dashboard

![Home Dashboard](screenshots/home.png)

### Insect Pest Identification

![Identification Interface](screenshots/identification.png)

### Identification History

![Identification History](screenshots/history.png)

### Configuration Settings

![Settings](screenshots/settings.png)

## Application Outputs

The application generates:

- Annotated insect pest images in PNG format
- Detection records in JSON format
- Identification history in CSV format
- Expert review packages in ZIP format

## Limitations

- Identification is restricted to insect categories
  represented in the trained model.
- Predictions may be influenced by image quality,
  illumination, insect size, occlusion and background.
- Crop selection is recorded as user-supplied metadata.
- Detection confidence is not a calibrated measure
  of identification correctness.
- Failure to detect an insect does not establish
  the absence of infestation.
- AI-generated predictions require appropriate
  domain-expert validation.

## Development Status

The current version is a beta release intended for
preliminary testing, usability evaluation and
scientific validation by domain experts.

## Developers

Developer and contributor information will be updated
following institutional approval.

## Citation

Formal citation and DOI information will be added
following software archival and publication.

## License

Software licensing information will be updated
following institutional approval.

## Acknowledgements

The institutional support and collaborative contributions
of ICAR-IARI and ICAR-IASRI are acknowledged.

## Disclaimer

The software is intended for research and AI-assisted
insect pest identification. Its predictions should not
be considered a substitute for expert diagnosis or
validated crop protection recommendations.
"# CruciferPestIdentifier" 
