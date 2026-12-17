.PHONY: setup db-up migrate backend frontend test lint docker-up

setup:
	cd backend && python -m pip install -r requirements-dev.txt
	cd frontend && npm ci

db-up:
	docker compose up -d db

migrate:
	cd backend && alembic upgrade head

backend:
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

test:
	cd backend && pytest tests/ -v
	cd frontend && npm test -- --run

lint:
	cd backend && ruff check .
	cd frontend && npm run lint

docker-up:
	docker compose up --build
