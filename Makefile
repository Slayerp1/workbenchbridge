.PHONY: help seed serve stdio test docker

help:
	@echo "make seed    - create demo databases"
	@echo "make serve   - run HTTP MCP server"
	@echo "make stdio   - run stdio MCP transport (requires WORKBENCHBRIDGE_TOKEN)"
	@echo "make test    - run unit tests"
	@echo "make docker  - build the container"

seed:
	python -m workbenchbridge seed-demo

serve:
	python -m workbenchbridge --config config/config.json serve

stdio:
	python -m workbenchbridge --config config/config.json stdio

test:
	python -m unittest discover -s tests -v

docker:
	docker build -t workbenchbridge:dev .
