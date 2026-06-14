.PHONY: install index run docker-build docker-index docker-up test clean

install:
	pip install -r requirements.txt

index:
	python -m scripts.build_indexes

index-cla:
	python -m scripts.build_indexes --only cla

index-news:
	python -m scripts.build_indexes --only news

run:
	uvicorn src.api:app --reload --host 0.0.0.0 --port 8000

test:
	pytest -q

docker-build:
	docker compose build

docker-index:
	docker compose run --rm indexer

docker-up:
	docker compose up api

clean:
	rm -rf chroma_db/* data/cache/* __pycache__ .pytest_cache
