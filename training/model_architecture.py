import tensorflow as tf
from tensorflow.keras import layers, models
from config import IMAGE_SIZE, CLASS_NAMES

def build_model(num_classes=len(CLASS_NAMES), fine_tune=False):
    inputs = layers.Input(shape=(*IMAGE_SIZE, 3), name="image")
    x = layers.RandomFlip("horizontal")(inputs)
    x = layers.RandomRotation(0.08)(x)
    x = layers.RandomZoom(0.10)(x)
    x = layers.Rescaling(1.0 / 127.5, offset=-1)(x)

    backbone = tf.keras.applications.MobileNetV2(
        input_shape=(*IMAGE_SIZE, 3), include_top=False, weights="imagenet"
    )
    backbone.trainable = fine_tune
    x = backbone(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.30)(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="class_probabilities")(x)
    model = models.Model(inputs, outputs, name="cattle_buffalo_classifier")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )
    return model
