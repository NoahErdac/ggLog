# ggLog API — Final Test Plan

## 1. Scope & Test Levels
* **Unit (`tests/unit/`):** Domain validators, boundary constraints, SQLite row serialization, and defect regressions.
* **Integration (`tests/integration/`):** Service-to-SQLite transactions, Flask route handlers, HTTP headers/MIME validation, SQL injection defense, and error-handler mocking.
* **System / Acceptance (`tests/e2e/`):** Multi-endpoint client journeys validating all three user stories and aggregate metric recalculations.

## 2. Equivalence Partitions & Boundary Values

| Input Field | Valid Equivalence Partitions | Invalid Equivalence Partitions | Boundary Values Tested |
| :--- | :--- | :--- | :--- |
| `title` | String of length `1..100` (after trim) | Empty/whitespace, length `> 100`, non-string | Lengths `0`, `1`, `100`, `101` |
| `platform` / `genre` | `None`, empty string, or string `1..50` chars | String length `> 50`, non-string | Lengths `0`, `1`, `50`, `51` |
| `status` | `"backlog"`, `"playing"`, `"played"` | Any other string, `None`, non-string | Exact membership checks |
| `hours_played` | Finite numeric `0.0 <= h <= 10000.0` | `< 0.0`, `> 10000.0`, `NaN`, `±Inf`, `bool`, string, `None` | `-0.01`, `0.0`, `0.1`, `10000.0`, `10000.01` |
| `rating` | Finite numeric `1.0 <= r <= 10.0` | `< 1.0`, `> 10.0`, `NaN`, `±Inf`, `bool`, string, `None` | `0.9`, `1.0`, `1.1`, `9.9`, `10.0`, `10.1` |

## 3. State-Transition Matrix (`PATCH /games/<id>/status`)

| Current State | Target: `backlog` | Target: `playing` | Target: `played` (valid metrics) | Target: `played` (missing/invalid metrics) |
| :--- | :--- | :--- | :--- | :--- |
| **`backlog`** | `400 Bad Request` | `200 OK` | `200 OK` | `422 Unprocessable Entity` |
| **`playing`** | `200 OK` | `400 Bad Request` | `200 OK` | `422 Unprocessable Entity` |
| **`played`** | `400 Bad Request` | `200 OK` (resets metrics) | `400 Bad Request` | `400 Bad Request` |

## 4. Coverage Target & Enforcement
* **Specification Target:** `>= 90%` statement coverage and `>= 85%` branch coverage.
* **CI Enforcement:** GitHub Actions runs `pytest --cov=app --cov-branch --cov-fail-under=90` across Python 3.11 and 3.12 on every push and pull request.