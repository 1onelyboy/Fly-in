MAP ?= maps/medium/03_priority_puzzle.txt

.PHONY: install run debug clean lint

install:
	uv sync

run:
	uv run python main.py $(MAP)

debug:
	uv run python -m pdb main.py $(MAP)

clean:
	find . -type d -name "__pycache__" -not -path "./.venv/*" -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache

lint:
	uv run flake8 .
	uv run mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs 