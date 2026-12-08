PYTHON ?= python3
VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(PY) -m pip

.PHONY: help setup run clean

help: ## Show available targets
	@printf '%s\n' \
		'  setup   Create .venv and install dependencies' \
		'  run     Run the fixed 30-trial simulation' \
		'  clean   Remove Python caches'

$(PY):
	$(PYTHON) -m venv $(VENV)

setup: $(PY) ## Create .venv and install dependencies
	$(PIP) install -r requirements.txt

run: setup ## Run the fixed simulation and write results/
	$(PY) -m loadbalancing

clean: ## Remove Python caches
	rm -rf build dist
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
