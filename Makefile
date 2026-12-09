PYTHON = python3

.PHONY: all coleta grafos metricas limpar

# Roda o menu iterativo
all: 
	cd src && $(PYTHON) integracao.py

