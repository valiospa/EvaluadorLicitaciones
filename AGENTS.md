# Repository Guidelines

## Project Structure & Module Organization
Core agent orchestration lives in `agent/`; each `agente_*` module encapsulates a sub-agent and shared utilities sit in `agent/tools/`. Prompts and reference artifacts (DOCX templates, CSVs) also live under `agent/tools/`. Infrastructure as code is under `infra/`, while deployment manifests (`cloudbuild*.yaml`, `Dockerfile`, `docker-compose.yml`) stay at the root. Evaluation inputs are organised in `tests/evals/`, and project metadata (`pyproject.toml`, `uv.lock`) defines the Python 3.12 environment.

## Build, Test, and Development Commands
The development workflow is orchestrated with Docker Compose. Run `docker-compose up --build` from the repository root to build the images and start the stack (app, nginx, and oauth2-proxy). Once the containers are running, execute tooling inside the app container—for example, `docker-compose exec app uv sync` to install dependencies and `docker-compose exec app uv run pytest` for the tool-level test suite. Makefile helpers (`make updateapp`, `make eval …`) remain available when you need to rebuild the production image or trigger ADK evaluations.

## Coding Style & Naming Conventions
Write Python with 4-space indentation, `snake_case` identifiers, and docstrings or inline comments only when clarifying non-obvious behavior. Maintain Spanish naming for agents (e.g., `agente_evaluador_cvs`) and keep instruction prompts in triple-quoted strings with consistent imperative tone. Externalized assets stay in `agent/tools/` and should use lowercase filenames with underscores.

## Testing Guidelines
Pytest is configured via `pytest.ini` to discover `test_*.py` files underneath `agent/tools/` and to treat `Test*` classes and `test_*` functions as entry points. Add or extend tests whenever a tool function or agent-side effect changes, preferring focused unit tests that exercise Markdown-to-DOCX transformations or data fetch routines. Ensure new fixtures respect the default asyncio function scope when interacting with async helpers.

## Commit & Pull Request Guidelines
Commits follow short present-tense summaries in Spanish (e.g., `estabiliza generación de formularios en DOCX`). Scope each commit to a logical change set and avoid mixing infra and agent updates unless required. Pull requests should describe the user-facing impact, reference related licitation issues or tickets, and include evaluation or pytest results when relevant. Attach screenshots only if the change affects rendered documents or dashboards exposed by ADK tooling.

## Security & Configuration Tips
Never commit real environment secrets; replicate new settings in `env.example` and reference them from README instructions. Treat `sessions_db.sqlite` as a local development artifact—exclude dumps or migrations from PRs. Terraform changes in `infra/` must be validated with `terraform plan` before running `make tfapply`, and any new Cloud resources should document access expectations for agents handling licitation data.
