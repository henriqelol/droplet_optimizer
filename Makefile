VENV_NAME = .venv
PYTHON = $(VENV_NAME)/bin/python
PIP = $(VENV_NAME)/bin/pip

all: install

## Cria e instala ambiente
install:
	python3 -m venv $(VENV_NAME)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt -r requirements-dev.txt

## Remove ambiente
clean-env:
	rm -rf $(VENV_NAME)

## Limpa todos relatórios e caches
clean-all: clean-env
	rm -rf reports/*
	find . -name "__pycache__" -type d -exec rm -rf {} +

## Executa o script principal
run:
	$(PYTHON) main.py

## Roda os testes
test:
	$(PYTHON) -m pytest -q
