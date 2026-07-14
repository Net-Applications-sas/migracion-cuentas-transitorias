# !This file works only in bash context, to use in Windows you must use GitBash
# Enable the specials commands to use make
.PHONY: test check fix clean git-graph

# Define the main command
.GLOBAL_GOAL := help

# *Basic commands to work with the local environment (files and folders)
help:
	@echo "Available commands:"
	@echo "  make help        Show this help message"
	@echo "  make test        Run the tests"
	@echo "  make check     	Run ruff linter checks"
	@echo "  make fix       	Auto-fix ruff linter issues"
	@echo "  make clean     	Remove cache and temporary files"
	@echo "  make git-graph 	Display a git logs history with flags and styles "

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
	@echo "Deleting python, ruff and pytest cache..."
	
	@find app -type d -name "__pycache__" -exec rm -rf {} +

	@rm -rf .pytest_cache
	@rm -rf .ruff_cache

	@echo "All items has ben deleted"


# *Commands to work with development tools
git-graph:
	@git log --graph --oneline --decorate --all ${FLAGS}

