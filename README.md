# Driver drowsiness detection

A webcam experiment that classifies two 24 × 24 grayscale eye crops with a Keras CNN. When both sleepy scores exceed 0.55 the counter increases by one. Other frames reduce the counter by one, down to zero. The overlay warns at 20 points.


```mermaid
flowchart LR
    A[Webcam] --> B[Face detection] --> C[Left and right eye crops] --> D[CNN] --> E[Frame counter] --> F[Alert]
```

## Reproduce the demo

1. Create a virtual environment and run `python -m pip install -r requirements.txt`.
2. Put labeled images under `data/train/awake`, `data/train/sleepy`, `data/val/awake` and `data/val/sleepy`. Set `EYE_DATA_DIR` to change the data root. Keep each person in one split.
3. From the repository root run `python train.py` to create `drowsiness_model.h5`. Images and weights are not bundled.
4. Run `python detector.py` with a webcam. Run `python -m unittest` to check the counter without a camera.

The threshold depends on frame rate, face alignment and lighting. The repository provides no independent safety or accuracy evaluation. Use the demo in a stationary setting only.
