.PHONY: help setup data train evaluate backend frontend test test-bci test-backend test-frontend up down seed clean

PYTHON ?= python
VENV_PYTHON := $(if $(wildcard .venv/Scripts/python.exe),.venv/Scripts/python.exe,$(if $(wildcard .venv/bin/python),.venv/bin/python,$(PYTHON)))

help:
	@echo "NeuroCare-BCI Makefile targets:"
	@echo "  make setup         - Install Python and Node dependencies"
	@echo "  make data          - Download NEMAR nm000141 dataset (default: 5 subjects)"
	@echo "  make data-all      - Download all 14 subjects of NEMAR nm000141"
	@echo "  make train         - Preprocess EEG data, train & evaluate classifiers"
	@echo "  make seed          - Run Alembic migrations and seed dummy database records"
	@echo "  make backend       - Start FastAPI backend locally on port 8000"
	@echo "  make frontend      - Start React frontend dev server on port 5173"
	@echo "  make test          - Run all BCI, backend, and frontend tests"
	@echo "  make up            - Start MySQL, backend, and frontend with docker-compose"
	@echo "  make down          - Stop docker-compose services"

setup:
	$(VENV_PYTHON) -m pip install -r bci/requirements.txt -r backend/requirements.txt
	cd frontend && npm install

data:
	$(VENV_PYTHON) bci/scripts/download_data.py --max-subjects 5

data-all:
	$(VENV_PYTHON) bci/scripts/download_data.py --all

train:
	$(VENV_PYTHON) -m bci.src.train --config bci/configs/default.yaml
	$(VENV_PYTHON) -m bci.src.evaluate --config bci/configs/default.yaml

seed:
	cd backend && ../$(VENV_PYTHON) -m alembic upgrade head
	$(VENV_PYTHON) -m backend.app.db.seed

backend:
	$(VENV_PYTHON) -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

frontend:
	cd frontend && npm run dev

test-bci:
	$(VENV_PYTHON) -m pytest bci/tests -v --cov=bci/src --cov-report=term-missing

test-backend:
	$(VENV_PYTHON) -m pytest backend/tests -v --cov=backend/app --cov-report=term-missing

test-frontend:
	cd frontend && npm test -- --run

test: test-bci test-backend test-frontend

up:
	docker-compose up --build

down:
	docker-compose down
