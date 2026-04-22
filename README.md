# Driver Drowsiness Detection System

This project implements a real-time driver drowsiness detection system using a webcam, OpenCV, and a Convolutional Neural Network (CNN).

## Features
- Real-time eye state detection (Awake/Sleepy).
- Alert system that triggers when drowsiness is detected for a sustained period.
- Presentation generator script.

## Files
- `detector.py`: Main script for real-time detection.
- `train.py`: Script for training the CNN model.
- `drowsiness_model.h5`: Pre-trained CNN model (ignored by git due to size).
- `generate_ppt.py`: Script to generate a presentation about the project.
- `requirements.txt`: List of dependencies.

## Setup
1. Create a virtual environment: `python -m venv .venv`
2. Activate it: `source .venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Run the detector: `python detector.py`
