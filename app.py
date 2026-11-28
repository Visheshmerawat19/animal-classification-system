from datetime import datetime
import os
import base64
import mimetypes
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, send_from_directory
from werkzeug.utils import secure_filename
from config import (BASE_DIR, UPLOAD_FOLDER, MAX_CONTENT_LENGTH, CLASS_NAMES_PATH,
                    MODEL_CONFIG_PATH, IMAGENET_WEIGHTS_PATH, IMAGENET_LABELS_PATH)
from utils.validation import validate_upload
from utils.uploads import save_upload
from utils.predictor import AnimalPredictor, ModelNotReadyError
from utils.database import init_db, add_prediction, get_recent_predictions, get_prediction_summary
from config import DATASET_RAW_DIR, CLASS_NAMES, MODEL_PATH

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "local-development-key-change-before-deployment")
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
init_db()

_predictor = None

def get_predictor():
    global _predictor
    if _predictor is None:
        _predictor = AnimalPredictor()
    return _predictor

def get_dataset_counts():
    extensions = {".jpg", ".jpeg", ".png", ".webp"}
    counts = {}
    for class_name in CLASS_NAMES:
        folder = DATASET_RAW_DIR / class_name
        counts[class_name] = sum(1 for path in folder.rglob("*")
                                 if path.is_file() and path.name != ".gitkeep"
                                 and path.suffix.lower() in extensions) if folder.exists() else 0
    return counts

def model_is_ready():
    return get_model_mode() != "unavailable"

def get_model_mode():
    if MODEL_PATH.exists() and CLASS_NAMES_PATH.exists() and MODEL_CONFIG_PATH.exists():
        return "project-trained"
    if IMAGENET_WEIGHTS_PATH.exists() and IMAGENET_LABELS_PATH.exists():
        return "imagenet-baseline"
    return "unavailable"

def private_preview_data(image_path):
    mime = mimetypes.guess_type(image_path.name)[0] or "image/jpeg"
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"

@app.errorhandler(413)
def too_large(_error):
    message = "Image is too large. Maximum allowed size is 10 MB."
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": message}), 413
    flash(message, "error")
    return redirect(url_for("classify"))

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/classify", methods=["GET", "POST"])
def classify():
    if request.method == "GET":
        return render_template("classify.html", model_ready=model_is_ready(), model_mode=get_model_mode())
    file = request.files.get("image")
    valid, message = validate_upload(file)
    if not valid:
        flash(message, "error")
        return redirect(url_for("classify"))
    try:
        saved_path, display_name = save_upload(file, app.config["UPLOAD_FOLDER"])
        result = get_predictor().predict(saved_path)
        add_prediction(display_name, result["prediction"], result.get("confidence"),
                       result["status"], datetime.now().isoformat(timespec="seconds"))
        return render_template("classify.html", result=result, uploaded_name=display_name,
                               uploaded_image_data=private_preview_data(saved_path),
                               model_ready=True, model_mode=get_model_mode())
    except ModelNotReadyError as exc:
        result = {"success": False, "status": "unavailable", "prediction": "Not analyzed",
                  "confidence": None,
                  "message": "The image passed file checks, but the classifier has not been trained yet. No animal prediction was made."}
        return render_template("classify.html", result=result, uploaded_name=display_name,
                               uploaded_image_data=private_preview_data(saved_path),
                               model_ready=False, model_mode="unavailable", setup_message=str(exc))
    except Exception:
        app.logger.exception("Prediction failed")
        flash("Could not analyze this image. Please try another valid image.", "error")
        return redirect(url_for("classify"))

@app.route("/api/predict", methods=["POST"])
def api_predict():
    selected_animal = request.form.get("animal_category", "").strip().capitalize()
    if selected_animal and selected_animal not in {"Cattle", "Buffalo"}:
        return jsonify({"success": False, "message": "Choose Cattle or Buffalo before analyzing the photo."}), 400
    file = request.files.get("image")
    valid, message = validate_upload(file)
    if not valid:
        return jsonify({"success": False, "prediction": "Unsupported image", "confidence": None,
                        "message": message}), 400
    try:
        saved_path, display_name = save_upload(file, app.config["UPLOAD_FOLDER"])
        result = get_predictor().predict(saved_path)
        add_prediction(display_name, result["prediction"], result.get("confidence"),
                       result["status"], datetime.now().isoformat(timespec="seconds"))
        result["filename"] = display_name
        result["animal_category"] = selected_animal or None
        result["model_mode"] = get_model_mode()
        return jsonify(result)
    except ModelNotReadyError as exc:
        return jsonify({"success": False, "message": str(exc)}), 503
    except Exception:
        app.logger.exception("API prediction failed")
        return jsonify({"success": False, "message": "Image analysis failed. Please try again."}), 500

@app.route("/api/health")
def health():
    model_ready = model_is_ready()
    return jsonify({"status": "ok", "model_ready": model_ready})

@app.route("/api/model-info")
def model_info():
    try:
        predictor = get_predictor()
        return jsonify({"model_ready": True, "classes": predictor.class_names,
                        "architecture": "MobileNetV2 ImageNet classification" if predictor.baseline_mode
                        else "MobileNetV2 project-trained classifier",
                        "model_mode": get_model_mode()})
    except ModelNotReadyError as exc:
        return jsonify({"model_ready": False, "message": str(exc)}), 503

@app.route("/api/performance")
def performance():
    import json
    path = BASE_DIR / "results" / "metrics.json"
    if not path.exists():
        return jsonify({"available": False, "message": "Train and evaluate the model first."})
    return jsonify({"available": True, **json.loads(path.read_text(encoding="utf-8"))})

@app.route("/results/<path:filename>")
def result_file(filename):
    from config import RESULTS_DIR
    return send_from_directory(RESULTS_DIR, filename)

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/how-it-works")
def how_it_works():
    return render_template("how_it_works.html")

@app.route("/dashboard")
def dashboard():
    import json
    sample_report_path = BASE_DIR / "results" / "sample_analysis.json"
    sample_analysis = json.loads(sample_report_path.read_text(encoding="utf-8")) if sample_report_path.exists() else None
    return render_template("dashboard.html", dataset_counts=get_dataset_counts(),
                           prediction_summary=get_prediction_summary(),
                           model_ready=model_is_ready(), model_mode=get_model_mode(),
                           sample_analysis=sample_analysis)

@app.route("/history")
def history():
    return render_template("history.html", predictions=get_recent_predictions(100))

@app.route("/contact")
def contact():
    return render_template("contact.html")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
