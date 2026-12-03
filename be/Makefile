PY := .venv/bin/python
PORT ?= 8000

.PHONY: help install db-up db-down run newmg mghead mgdown test lint fmt eval sweep sanity

help:  ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

install:  ## create .venv (Python 3.12 via uv) and install dependencies
	uv venv --python 3.12 .venv
	uv pip install --python $(PY) -r requirements-dev.txt
	@test -f .env || cp .env.ex .env

db-up:  ## start Postgres (port 5434) and wait for it
	docker compose up -d --wait db

db-down:  ## stop Postgres (data is kept in a volume)
	docker compose stop db

run:  ## start the API on :8000 (docs at /docs)
	.venv/bin/fastapi dev src/main.py --port $(PORT)

newmg:  ## make newmg name="add something": autogenerate a migration
	.venv/bin/alembic revision --autogenerate -m "$(name)"

mghead:  ## apply all migrations
	.venv/bin/alembic upgrade head

mgdown:  ## roll back the last migration
	.venv/bin/alembic downgrade -1

test:  ## unit + contract tests (k=<pattern> to filter, e.g. make test k=recursive)
	$(PY) -m pytest -q $(if $(k),-k $(k),)

lint:  ## ruff check
	.venv/bin/ruff check src tests scripts

fmt:  ## ruff format
	.venv/bin/ruff format src tests scripts

eval:  ## one run: make eval D=large/01_fixed_size S=fixed_size P='size=500 overlap=50' [R=bm25 K=5 N=300]
	$(PY) -m scripts.eval run --dataset $(D) --strategy $(S) $(if $(P),--params $(P),) \
		--retriever $(or $(R),bm25) --k $(or $(K),5) --max-questions $(or $(N),300)

sweep:  ## grid: make sweep D=large/01_fixed_size S=fixed_size G='size=200,500,1000 overlap=0,50'
	$(PY) -m scripts.eval sweep --dataset $(D) --strategy $(S) --grid $(G) \
		--retriever $(or $(R),bm25) --k $(or $(K),5) --max-questions $(or $(N),300)

sanity:  ## check the evaluator itself before trusting any number
	$(PY) -m scripts.eval sanity
