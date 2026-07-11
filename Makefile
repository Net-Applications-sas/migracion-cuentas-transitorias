# Enable the specials commands to use make
.PHONY: test check fix

# Define the main command
.GLOBAL_GOAL := help
# Constants definition
CLEAN_ITEMS := .pytest_cache/ .ruff_cache/ app/__pycache__ .venv/

help:
	@echo "Available commands:"
	@echo "  make help      Show this help message"
	@echo "  make test      Run the tests"
	@echo "  make check     Run ruff linter checks"
	@echo "  make fix       Auto-fix ruff linter issues"
	@echo "  make clean     Remove cache and temporary files"

# Make the test
test:
	uv run pytest tests -vv

# Check with the linter
check:
	ruff check

# Fix ruff possible warnings
fix:
	ruff check --fix $(FLAGS)

clean:
	@echo Deleting no needed files...
	@for f in $(CLEAN_ITEMS); do [ -f "$$f" ] && rm -f "$$f" && echo "$$f deleted" || [ -d "$$f" ] && rm -rf "$$f" && echo "$$f eliminado" || echo "$$f no existe"; done
	@echo All items has ben deleted