# Image Based Animal Type Classification for Cattle and Buffaloes

A Flask application for classifying cattle and buffalo photos, with a MobileNetV2 training pipeline and an ImageNet baseline that works before a project-specific dataset is ready.

## Features

- Responsive Flask website with home, upload, about, methodology, performance, history, and project information pages.
- JPG, JPEG, PNG, and WEBP upload validation, image preview, size and dimension checks, and corrupt-file rejection.
- SQLite prediction history.
- Three-class MobileNetV2 training, validation-based rejection threshold calibration, held-out evaluation, and plots.
- Dataset validation for missing classes, nested images, invalid files, duplicates, and substantial class imbalance.
- Bundled MobileNetV2 ImageNet fallback: maps its `ox` label to cattle and `water_buffalo` to buffalo; other top labels are marked unsupported.
- Cattle/Buffalo cards open a camera, gallery, or file-picker dialog with a preview before analysis.

## Dataset and licensing

Raw images belong in `dataset/raw/cattle/`, `dataset/raw/buffalo/`, and `dataset/raw/other/`. Nested folders are supported. The `other` class should include varied animals, people, vehicles, and objects. Inspect labels and license terms before copying any dataset into these folders. Candidate Kaggle sources and their unverified license status are recorded in [dataset/SOURCES.md](dataset/SOURCES.md).

No dataset images are included in this checkout. Do not train or report performance until the source license, class mapping, and image labels have been reviewed. The pipeline reports image counts and stops when a class has fewer than 10 unique, valid files; that is only a technical minimum, not a reliable dataset size.

## Windows setup

The project targets Python 3.10 and TensorFlow 2.10.1 for native Windows compatibility. Activate the existing environment and install dependencies with:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The current `.venv` already has the pinned requirements installed. Kaggle CLI is optional. Configure your Kaggle credentials locally using Kaggle's documented process; never put tokens in this repository. Download archives to a temporary location, inspect their Data Cards and annotations, and record the version/license in `dataset/SOURCES.md` before using them.

## Dataset validation and preparation

```powershell
python training/check_dataset.py
python training/prepare_dataset.py
```

Preparation creates `dataset/processed/{train,validation,test}/` with a deterministic 70/15/15 split. Exact duplicate files are rejected before splitting, and raw files remain unchanged. Do not place near-duplicate photos of the same animal across splits; exact hashing cannot identify near-duplicates or related photographs.

## Training and evaluation

```powershell
python training/train_model.py
python training/evaluate_model.py
```

Training uses ImageNet MobileNetV2 weights (downloaded on first use), RGB images resized to 224 x 224, augmentation, early stopping, a best-checkpoint callback, and learning-rate reduction. It saves `models/best_model.keras`, class/config metadata, and training plots. Evaluation writes held-out test metrics, a text classification report, and the confusion matrix into `results/`.

When a trained project model exists, it is used first. Otherwise the bundled general ImageNet model can provide an initial result. It is not fine-tuned or calibrated on the project's dataset, so it is a demonstration and not a reliable academic performance claim. ImageNet class labels are limited; unrelated objects whose top label is not `ox` or `water_buffalo` are marked unsupported. Confidence is not a guarantee. After adding licensed project images, the custom model's rejection threshold is selected on validation data, then metrics must be measured on held-out test data.

## Website

```powershell
python app.py
```

Open http://127.0.0.1:5000/. The Cattle and Buffalo cards open the photo upload dialog. The local preview includes four sample uploads (cattle, buffalo, an unrelated handwritten page, and an ambiguous bovine photo); this is a small smoke check, not a held-out accuracy evaluation. The performance page remains unavailable until a project model has been trained and evaluated.

On the homepage, choose **Cattle** or **Buffalo** to open the photo dialog. It supports a live camera preview (camera permission required on HTTPS or localhost), gallery selection, and file browsing. Uploads are limited to 10 MB and are not exposed through a public `/uploads/` URL.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The automated tests cover page routes, health response, upload validation, corrupt images, valid prediction flow with a controlled predictor, rejection policy, and model input preprocessing. They do not claim model accuracy.

## Limitations and deployment

Dataset diversity, label accuracy, class balance, and independent test quality determine model performance. Confidence scores are not guarantees. The Flask server is for local demonstration: change the development secret key, disable debug mode, and review retention and security before deployment.

### Deploy to Render

The repository includes a Render Blueprint. In Render, create a **Blueprint** from this GitHub repository and apply the `render.yaml` configuration. It pins Python 3.10 for TensorFlow 2.10.1 and generates a production Flask secret automatically.

The included free web service uses ephemeral storage: uploaded files and SQLite prediction history can be lost when the service restarts or redeploys. Free services can also spin down when idle. Use a paid instance with a persistent disk if prediction history and uploads must survive restarts.
