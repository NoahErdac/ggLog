# PlayLog API: Test Suite Documentation

This directory contains the comprehensive automated test suite for the **PlayLog API**. Because this project is developed for **SE 413/513 – Software Testing**, the architecture and workflow are highly testing-centric, prioritizing modularity, isolated business logic, and rigorous test-design techniques over feature bloat.

## 🔄 Test-Driven Development (TDD) Workflow

Development of this API follows a strict **Red-Green-Refactor** TDD lifecycle to ensure all code is testable by design:

1. **Red (Write the Test):** Before implementing a feature (e.g., a validator for game ratings), a test is written based strictly on the requirements specification. The test will initially fail.
2. **Green (Write the Code):** The minimal amount of application code is written in the `app/` directory to make the test pass.
3. **Refactor:** The application code is optimized for readability and performance while the test suite ensures no regressions occur.

By applying TDD, business logic in `validators.py` and `services.py` is entirely decoupled from the Flask web framework, making it fast and deterministic to test.

---

## 📂 Test Architecture & Levels

The suite is divided into three distinct levels of testing to ensure both isolated correctness and systemic integrity.

### 1. Unit Testing (`tests/unit/`)
Tests individual functions and domain models in complete isolation. 
* **`test_validators.py`**: Verifies domain rules without any database or web-server overhead. Heavily utilizes **Equivalence Partitioning (EP)** and **Boundary-Value Analysis (BVA)**.
  * *Example:* Testing rating constraints (1.0 to 10.0) by explicitly checking boundaries (0.9, 1.0, 5.0, 10.0, 10.1).
* **`test_models.py`**: Validates data models and state-transition rules (ensuring a game cannot jump from `backlog` to `played` without providing completion metrics).

### 2. Integration Testing (`tests/integration/`)
Verifies that the isolated components communicate correctly.
* **`test_services.py`**: Tests the interaction between the core business logic and the database using an ephemeral SQLite `:memory:` database.
* **`test_routes.py`**: Uses the Flask `test_client` to verify HTTP behavior, ensuring JSON serialization, correct HTTP headers, and expected status codes (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable Entity`).

### 3. End-to-End (E2E) Testing (`tests/e2e/`)
Simulates complete user journeys.
* **`test_workflows.py`**: Chains multiple API calls together to verify state persistence across the system. 
  * *Example Journey:* `POST` a new game -> `PATCH` status to `playing` -> `PATCH` status to `played` (with hours/rating) -> `GET /stats` to ensure the new data is accurately reflected in the aggregations.

---

## 🛠️ Test Design Techniques & Fixtures

### Applied Test Techniques
* **Equivalence Partitioning (EP) & Boundary-Value Analysis (BVA):** Applied to all numerical inputs (`hours_played`, `rating`) and string limits (`title` length).
* **State-Transition Testing:** Maps and tests the legal and illegal pathways in the game lifecycle (`backlog` -> `playing` -> `played`).
* **Control-Flow Analysis:** Used to ensure high statement and branch coverage, specifically targeting conditional logic in Flask error handlers and data aggregations.

### Pytest Markers
Tests are decorated with custom markers (defined in `pytest.ini`) to categorize test behavior and allow for selective execution:
* `@pytest.mark.positive` - Validates the "happy path" and expected successful behaviors.
* `@pytest.mark.negative` - Verifies error handling, malformed payloads, and exception raising.
* `@pytest.mark.boundary` - Specifically flags tests targeting edge cases and boundary values.

### Fixtures & Mocking (`conftest.py`)
To prevent test pollution and ensure determinism, `conftest.py` provides crucial setup/teardown automation:
* **Database Isolation:** A fixture provisions a fresh SQLite `:memory:` database, creates all tables before each test runs, and drops them afterward.
* **Test Doubles / Mocks:** Uses `unittest.mock.Mock` or `patch` to stub out external dependencies or simulate specific internal failure states (e.g., simulating a database connection drop to test HTTP 500 error handlers) without affecting the actual database state.

---

## 🚀 Execution & Coverage

This project uses `pytest` as the test runner and `pytest-cov` to measure structural coverage.

**Run the entire test suite:**
```bash
pytest
```
**Run tests by specific level:**

```bash
pytest tests/unit/
pytest tests/integration/
```
**Run tests by custom marker**:
```bash
pytest -m boundary
pytest -m negative
```

**Generate coverage report:**

Verify the project's > 90% statement and branch coverage goal:
```bash
pytest --cov=app --cov-report=term-missing --cov-branch

# AND
pytest --cov=app --cov-report=html --cov-branch
```
