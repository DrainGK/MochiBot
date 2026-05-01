run:
	python main.py

test:
	python -m pytest tests/ -v

install:
	pip install -r requirements.txt
