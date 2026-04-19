# Legalize-BR POC

This project is a Proof of Concept (POC) for turning Brazilian legislation into a version-controlled Git repository.

## Features
- **Discovery**: Scrapes the list of Constitutional Amendments from Planalto.
- **Ingestion**: Fetches consolidated text for specific dates from `normas.leg.br` using Playwright.
- **Versioning**: Creates a Git repository where each amendment is a commit with its original date.

## Usage
1. Install dependencies: `uv sync`
2. Run the POC: `PYTHONPATH=src uv run python src/brazil_laws/git_engine.py`

## Structure
- `src/brazil_laws/discovery.py`: Scrapes amendment lists and dates.
- `src/brazil_laws/ingestion.py`: Fetches historical HTML content.
- `src/brazil_laws/processor.py`: Converts HTML to Markdown.
- `src/brazil_laws/git_engine.py`: Orchestrates the Git repo creation.
