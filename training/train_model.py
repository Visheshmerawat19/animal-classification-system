import json
from pathlib import Path
import sys
import tensorflow as tf
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATASET_PROCESSED_DIR, MODEL_DIR, MODEL_PATH, CLASS_NAMES_PATH, MODEL_CONFIG_PATH, IMAGE_SIZE, CLASS_NAMES
from training.model_architecture import build_model

BATCH_SIZE = 32
EPOCHS = 12

def make_dataset(split, shuffle):
    return tf.keras.utils.image_dataset_from_directory(
        DATASET_PROCESSED_DIR / split,
        labels="inferred",
        label_mode="int",
        class_names=CLASS_NAMES,
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        shuffle=shuffle,
        seed=42
    ).prefetch(tf.data.AUTOTUNE)

def main():
    for split in ("train", "validation"):
        if not (DATASET_PROCESSED_DIR / split).exists():
            raise SystemExit("Dataset splits are missing. Run: python training/prepare_dataset.py")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    train_ds = make_dataset("train", True)
    val_ds = make_dataset("validation", False)
    model = build_model()
    callbacks = [
        tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=4, restore_best_weights=True),
        tf.keras.callbacks.ModelCheckpoint(MODEL_PATH, monitor="val_loss", save_best_only=True),
        tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.3, patience=2)
    ]
    history = model.fit(train_ds, validation_data=val_ds, epochs=EPOCHS, callbacks=callbacks)
    # Calibrate the support-vs-other threshold from held-out validation data.
    best_model = tf.keras.models.load_model(MODEL_PATH)
    validation_labels = tf.concat([labels for _, labels in val_ds], axis=0).numpy()
    validation_probabilities = best_model.predict(val_ds, verbose=0)
    other_index = CLASS_NAMES.index("other")
    support_scores = 1.0 - validation_probabilities[:, other_index]
    is_supported = validation_labels != other_index
    candidates = sorted(set([0.0, 1.0, *support_scores.tolist()]))
    threshold = 0.65
    best_balanced_accuracy = -1.0
    for candidate in candidates:
        accepted = support_scores >= candidate
        sensitivity = (accepted & is_supported).sum() / max(1, is_supported.sum())
        specificity = (~accepted & ~is_supported).sum() / max(1, (~is_supported).sum())
        balanced_accuracy = (sensitivity + specificity) / 2
        if balanced_accuracy > best_balanced_accuracy:
            threshold, best_balanced_accuracy = float(candidate), float(balanced_accuracy)
    CLASS_NAMES_PATH.write_text(json.dumps(CLASS_NAMES, indent=2), encoding="utf-8")
    MODEL_CONFIG_PATH.write_text(json.dumps({"architecture":"MobileNetV2","image_size":IMAGE_SIZE,
        "confidence_threshold":threshold,"threshold_method":"validation support-vs-other balanced accuracy",
        "validation_balanced_accuracy":best_balanced_accuracy,"class_names":CLASS_NAMES}, indent=2), encoding="utf-8")
    Path("results").mkdir(exist_ok=True)
    (Path("results") / "training_history.json").write_text(
        json.dumps({key: [float(value) for value in values] for key, values in history.history.items()}, indent=2),
        encoding="utf-8")
    import matplotlib.pyplot as plt
    plt.figure()
    plt.plot(history.history["accuracy"], label="Training accuracy")
    plt.plot(history.history["val_accuracy"], label="Validation accuracy")
    plt.xlabel("Epoch"); plt.ylabel("Accuracy"); plt.legend(); plt.tight_layout()
    plt.savefig("results/accuracy_graph.png"); plt.close()
    plt.figure()
    plt.plot(history.history["loss"], label="Training loss")
    plt.plot(history.history["val_loss"], label="Validation loss")
    plt.xlabel("Epoch"); plt.ylabel("Loss"); plt.legend(); plt.tight_layout()
    plt.savefig("results/loss_graph.png"); plt.close()
    print(f"Training complete. Model saved to {MODEL_PATH}")

if __name__ == "__main__":
    main()
