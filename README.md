# ggLog

A lightweight, testing-first RESTful web service built with **Flask** and **SQLite** for cataloging personal video games, tracking lifecycle states (`backlog` -> `playing` -> `played`), logging completion hours and ratings (1.0–10.0), and computing catalog analytics.

Developed for **SE 413/513 – Software Testing (Fall 2026)** under **Track B (Testing a Newly-Developed System)**.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/games` | Add a new game (defaults to `backlog`) |
| `GET` | `/games` | List all games (optional `?status=backlog\|playing\|played`) |
| `GET` | `/games/<id>` | Retrieve a single game by ID |
| `PATCH` | `/games/<id>/status` | Transition status (`played` requires `hours_played` & `rating`) |
| `DELETE` | `/games/<id>` | Delete a game from the catalog |
| `GET` | `/stats` | Get total games, counts per bucket, total hours, and average rating |

## Setup & Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Running Tests and Coverage
```
# Run full suite with statement and branch coverage
pytest --cov=app --cov-branch --cov-report=term-missing

# Generate HTML coverage report (opens at htmlcov/index.html)
pytest --cov=app --cov-branch --cov-report=html

# Run targeted test markers
pytest -m boundary
pytest -m state_transition
pytest -m acceptance
pytest -m regression
```

## Documentation
`docs/project_specification/pdf` - Project Specification

`docs/test_plan.md` - Equivalence partitions, boundary tables, state-transition matrix

`docs/defect_log.md` - Logged defects, root causes, and linked regression tests

`tests/README.md` - Test architecture and TDD workflow