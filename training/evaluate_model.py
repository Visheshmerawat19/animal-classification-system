import json
from pathlib import Path
import sys
import numpy as np
import tensorflow as tf
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report, confusion_matrix, ConfusionMatrixDisplay, accuracy_score
from config import DATASET_PROCESSED_DIR, MODEL_PATH, CLASS_NAMES, IMAGE_SIZE

def main():
    if not MODEL_PATH.exists():
        raise SystemExit("Trained model not found. Run python training/train_model.py first.")
    test_dir = DATASET_PROCESSED_DIR / "test"
    ds = tf.keras.utils.image_dataset_from_directory(
        test_dir, labels="inferred", label_mode="int", class_names=CLASS_NAMES,
        image_size=IMAGE_SIZE, batch_size=32, shuffle=False
    )
    model = tf.keras.models.load_model(MODEL_PATH)
    y_true = np.concatenate([y.numpy() for _, y in ds])
    probs = model.predict(ds, verbose=1)
    y_pred = np.argmax(probs, axis=1)
    report = classification_report(y_true, y_pred, target_names=CLASS_NAMES, output_dict=True, zero_division=0)
    metrics = {"test_accuracy": float(accuracy_score(y_true, y_pred)), "classification_report": report,
               "class_names": CLASS_NAMES}
    history_path = Path("results/training_history.json")
    if history_path.exists():
        history = json.loads(history_path.read_text(encoding="utf-8"))
        metrics["training_accuracy"] = history.get("accuracy", [])
        metrics["validation_accuracy"] = history.get("val_accuracy", [])
        metrics["training_loss"] = history.get("loss", [])
        metrics["validation_loss"] = history.get("val_loss", [])
    Path("results").mkdir(exist_ok=True)
    Path("results/metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    Path("results/classification_report.txt").write_text(
        classification_report(y_true, y_pred, target_names=CLASS_NAMES, zero_division=0), encoding="utf-8")
    disp = ConfusionMatrixDisplay(confusion_matrix(y_true, y_pred), display_labels=CLASS_NAMES)
    disp.plot(cmap="Greens", xticks_rotation=30); plt.tight_layout()
    plt.savefig("results/confusion_matrix.png"); plt.close()
    print(f"Test accuracy: {metrics['test_accuracy']:.4f}")
    print("Saved genuine test metrics in results/metrics.json")

if __name__ == "__main__":
    main()
