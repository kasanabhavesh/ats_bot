.PHONY: install test doctor rebuild restart

install:
	pip install -e ".[dev]"
	playwright install chromium

test:
	pytest

doctor:
	recruit doctor

restart:
	@echo "Ctrl+C the running worker in its Terminal tab, then run: recruit worker start"

rebuild:
	pip install -e ".[dev]"
	@echo "Ctrl+C worker if running, then: recruit worker start"
