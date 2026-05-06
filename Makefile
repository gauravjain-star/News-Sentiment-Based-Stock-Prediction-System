PY=python
PIP=pip

.PHONY: backend-install backend-run frontend-install frontend-run mongo-up dev

backend-install:
	cd backend && $(PIP) install -r requirements.txt

backend-run:
	cd backend && uvicorn main:app --reload --port 8000

frontend-install:
	cd frontend && npm install

frontend-run:
	cd frontend && npm run dev

mongo-up:
	docker run -d --name signal-mongo -p 27017:27017 mongo:7

dev:
	docker compose up --build
