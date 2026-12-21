PY ?= .venv/bin/python

.PHONY: setup build excel test lint dashboard

setup:
	python3 -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements-dev.txt

build:
	$(PY) -m storage.build

excel:
	$(PY) -m storage.build --excel

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .

dashboard:
	$(PY) -m streamlit run dashboard/app.py
