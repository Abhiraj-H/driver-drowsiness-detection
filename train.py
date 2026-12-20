import os
import sys

# Auto-activate local .venv to prevent macOS global environment conflicts
venv_python = os.path.abspath(os.path.join(os.path.dirname(__file__), '.venv', 'bin', 'python'))
if os.path.exists(venv_python) and sys.executable != venv_python:
    print(f"Relaunching using virtual environment: {venv_python}")
    os.execv(venv_python, [venv_python] + sys.argv)

import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout

def build_model(input_shape=(24, 24, 1)):
    model = Sequential([
        Conv2D(32, (3, 3), activation='relu', input_shape=input_shape),
        MaxPooling2D((2, 2)),
        Conv2D(64, (3, 3), activation='relu'),
        MaxPooling2D((2, 2)),
        Conv2D(128, (3, 3), activation='relu'),
        MaxPooling2D((2, 2)),
        Dropout(0.25),
        Flatten(),
        Dense(128, activation='relu'),
        Dropout(0.5),
        Dense(2, activation='softmax') # 2 classes: 0 - Closed, 1 - Open
    ])
    
    model.compile(optimizer='adam', 
                  loss='categorical_crossentropy', 
                  metrics=['accuracy'])
    return model

def main():
    root = os.environ.get("EYE_DATA_DIR", "data")
    train_dir = os.path.join(root, "train")
    val_dir = os.path.join(root, "val")
    
    if not os.path.exists(train_dir) or not os.path.exists(val_dir):
        print(f"Dataset directories not found. Please ensure {train_dir} and {val_dir} exist.")
        return

    train_datagen = ImageDataGenerator(rescale=1./255, 
                                       rotation_range=15, 
                                       zoom_range=0.15,
                                       width_shift_range=0.1,
                                       height_shift_range=0.1)
    val_datagen = ImageDataGenerator(rescale=1./255)

    train_generator = train_datagen.flow_from_directory(
        train_dir,
        target_size=(24, 24),
        color_mode='grayscale',
        batch_size=32,
        class_mode='categorical'
    )

    val_generator = val_datagen.flow_from_directory(
        val_dir,
        target_size=(24, 24),
        color_mode='grayscale',
        batch_size=32,
        class_mode='categorical'
    )

    print(f"Class Indices: {train_generator.class_indices}")

    model = build_model()
    
    # Train the model
    print("Starting training...")
    history = model.fit(
        train_generator,
        epochs=15,
        validation_data=val_generator
    )

    model.save('drowsiness_model.h5')
    print("Model saved to drowsiness_model.h5")

if __name__ == "__main__":
    main()
