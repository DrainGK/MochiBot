run:
	python main.py

test:
	python -m pytest tests/ -v

install:
	pip install pygame opencv-python mediapipe pillow numpy pytest
