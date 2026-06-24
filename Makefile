SHELL := /bin/bash

.PHONY: install api frontend lint test docker-build docker-up docker-down worker aws-init aws-plan aws-apply aws-deploy

install:
	python -m pip install --upgrade pip
	pip install -r requirements.txt

api:
	uvicorn src.api.app:app --host 0.0.0.0 --port 8080

frontend:
	PYTHONPATH=. streamlit run frontend/app.py

lint:
	python -m py_compile src/**/*.py

test:
	pytest -q

docker-build:
	docker build -t regintel-rag:latest .

docker-up:
	docker compose up --build

worker:
	python -m arq src.workers.tasks.WorkerSettings

docker-down:
	docker compose down

aws-init:
	bash deploy/aws/scripts/terraform.sh init

aws-plan:
	bash deploy/aws/scripts/terraform.sh plan

aws-apply:
	bash deploy/aws/scripts/terraform.sh apply

aws-deploy:
	bash deploy/aws/scripts/deploy-ecs.sh
