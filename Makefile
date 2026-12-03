PY := uv run python
PREPARE := $(sort $(wildcard scripts/prepare/[0-9]*.py))

.PHONY: help data validate clean-data be-install be fe-install fe fe-check

help:  ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

data:  ## download the benchmarks and build every large dataset (MAX=2000 questions each)
	@for s in $(PREPARE); do echo "== $$s"; $(PY) $$s --max-questions $(or $(MAX),2000) || exit 1; done
	@python3 scripts/validate_datasets.py

validate:  ## check every dataset (toy and large)
	@python3 scripts/validate_datasets.py

clean-data:  ## delete the generated large datasets (downloads in data/raw are kept)
	rm -rf datasets/large/*

be-install:  ## create be/.venv and install the API's dependencies (uv)
	cd be && make install

be:  ## the API on http://127.0.0.1:8000: starts Postgres (:5434), applies migrations, reloads on save
	cd be && $(MAKE) db-up && $(MAKE) mghead && $(MAKE) run

fe-install:  ## install the results UI's packages (pnpm)
	cd fe && pnpm install

fe:  ## the results UI on http://localhost:3100 (start the API first with make be)
	cd fe && pnpm dev

fe-check:  ## typecheck + lint the results UI
	cd fe && pnpm typecheck && pnpm lint
