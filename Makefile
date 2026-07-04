# Developer workflow shortcuts.
.PHONY: install dev up down test lint format migrate

install:
	cd backend && pip install -r requirements-dev.txt

dev:
	cd backend && uvicorn app.main:app --reload --port 8000

up:
	docker compose up --build -d

down:
	docker compose down

test:
	cd backend && pytest -v

lint:
	cd backend && ruff check app tests && ruff format --check app tests

format:
	cd backend && ruff format app tests && ruff check --fix app tests

migrate:
	cd backend && alembic upgrade head
