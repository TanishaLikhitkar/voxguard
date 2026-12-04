# VoxGuard - AI Voice Agent Safety & Invariant Verification

**Yubi Engineering Campus Challenge - Problem 4**

VoxGuard is a safety gateway for AI-powered voice agents. It validates agent-requested actions before execution, enforces authorization and user-confirmation requirements, detects suspicious or repeated requests, and maintains an auditable record of decisions.

The project demonstrates how potentially unsafe actions can be intercepted and evaluated before reaching protected tools.

## 1. Problem Statement

AI voice agents can interpret user requests and invoke tools to perform actions such as retrieving account information, updating profiles, sending messages, or initiating transactions.

However, an agent's decision to invoke a tool does not automatically establish that the action is authorized, safe, or correctly ordered.

VoxGuard addresses this problem by introducing an independent verification layer between the AI agent and protected tools.

## 2. Key Features

- **Authorization enforcement:** Checks authentication, explicit user confirmation, and required permission scopes.
- **Action validation:** Validates action types and required arguments before execution.
- **Replay protection:** Detects duplicate event IDs and invalid event sequences.
- **Risk detection:** Identifies suspicious patterns, including repeated failed attempts.
- **Protected execution:** Uses a gateway-controlled capability token to restrict access to protected tools.
- **Audit logging:** Records allowed and blocked actions with decision reasons and risk indicators.
- **Automated testing:** Includes unit, integration, adversarial, and concurrency tests.
- **Monitoring dashboard:** Displays security summaries, execution information, benchmark data, and recent audit activity.

All tool actions are simulated. No real financial transaction or external account modification is performed.

## 3. System Architecture

```text
AI Voice Agent / Event Input
             |
             v
       Safety Gateway
             |
             v
        Risk Detector
             |
             v
        Policy Engine
             |
          Decision
          /      \
       BLOCK     ALLOW
         |         |
         v         v
      Audit    Protected Tool
      Logger     Executor
                    |
                    v
              Simulated Result
                    |
                    v
                 Audit Log
```

The gateway coordinates risk assessment, policy evaluation, protected execution, and audit recording.

## 4. Technology Stack

- **Language:** Python 3.12
- **Data validation:** Pydantic
- **Testing:** Pytest
- **Concurrency:** Python threading and locks
- **Dashboard:** HTML, CSS, JavaScript
- **Server:** Python standard-library HTTP server
- **Data format:** JSON

Exact Python package versions are pinned in `requirements.txt`.

## 5. Project Structure

```text
voxguard/
â”œâ”€â”€ README.md
â”œâ”€â”€ SUBMISSION.md
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ .gitignore
â”œâ”€â”€ setup_and_run.py
â”œâ”€â”€ run_voxguard.py
â”œâ”€â”€ src/
â”‚   â””â”€â”€ voxguard/
â”‚       â”œâ”€â”€ __init__.py
â”‚       â”œâ”€â”€ models.py
â”‚       â”œâ”€â”€ policy.py
â”‚       â”œâ”€â”€ tools.py
â”‚       â”œâ”€â”€ gateway.py
â”‚       â”œâ”€â”€ audit.py
â”‚       â””â”€â”€ risk.py
â”œâ”€â”€ tests/
â”‚   â”œâ”€â”€ unit/
â”‚   â”œâ”€â”€ integration/
â”‚   â””â”€â”€ adversarial/
â”œâ”€â”€ examples/
â”‚   â””â”€â”€ valid_event.json
â”œâ”€â”€ scripts/
â”‚   â”œâ”€â”€ benchmark.py
â”‚   â”œâ”€â”€ dashboard_server.py
â”‚   â””â”€â”€ generate_demo_data.py
â”œâ”€â”€ dashboard/
â”‚   â””â”€â”€ index.html
â”œâ”€â”€ docs/
â”‚   â””â”€â”€ architecture.md
â””â”€â”€ artifacts/
    â”œâ”€â”€ audit_log.json
    â””â”€â”€ benchmark.json
```

## 6. Setup and One-Command Evaluation

**Prerequisites:**
- Python 3.12
- pip
- Internet access for installing dependencies on the first run

Clone the repository:

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd voxguard
```

Run the complete setup and sample evaluation workflow with one command.

**Windows PowerShell:**

```powershell
py -3.12 setup_and_run.py
```

**Linux/macOS:**

```bash
python3.12 setup_and_run.py
```

The setup runner:

1. Creates the project virtual environment if it does not already exist.
2. Installs the exact pinned dependencies from `requirements.txt`.
3. Executes the automated test suite.
4. Processes the sample evaluation events.
5. Generates the sample audit log at `artifacts/audit_log.json`.

The workflow exits after evaluation rather than leaving a server running.

A successful run prints the test result, confirms generation of the sample audit records, and reports elapsed execution time.

## 7. Run the Dashboard

After completing setup, launch the dashboard.

**Windows PowerShell:**

```powershell
.\.venv\Scripts\python.exe run_voxguard.py
```

**Linux/macOS:**

```bash
./.venv/bin/python run_voxguard.py
```

Open the dashboard in your browser:

```text
http://localhost:8000/
```

The dashboard displays sample security and execution information generated by the project.

Press `CTRL+C` in the terminal to stop the server.

## 8. Run Automated Tests

Execute the complete test suite:

```bash
python run_voxguard.py test
```

The current test suite contains **35 passing tests** across:

- Unit tests
- Integration tests
- Adversarial scenarios
- Concurrency scenarios

Latest recorded result: **35 passed**.

## 9. Run Benchmarks

Run the benchmark script:

```bash
python run_voxguard.py benchmark
```

The benchmark evaluates event processing under different worker counts and records throughput and latency measurements.

The latest 5,000-event benchmark recorded:

| Workers | Throughput (events/sec) | Average latency (ms) | Median latency (ms) | P95 latency (ms) |
|---:|---:|---:|---:|---:|
| 1 | 15,547.56 | 0.0450 | 0.0210 | 0.0562 |
| 2 | 6,831.13 | 0.2317 | 0.0362 | 0.5071 |
| 4 | 4,260.39 | 0.8423 | 0.9762 | 1.1038 |
| 8 | 3,627.41 | 1.9886 | 2.0193 | 2.4438 |

All four runs processed 5,000 events, recorded 5,000 audit records, and executed 5,000 simulated actions.

Throughput decreased as worker count increased in this experiment, indicating that concurrency overhead outweighed parallelism benefits for this workload. These are local prototype measurements, not production capacity guarantees. Results are from a single benchmark run and should not be interpreted as statistically established performance.

## 10. Security and Limitations

- All protected tool actions are simulated.
- Authorization and confirmation are evaluated independently of the agent's request.
- Replay and sequence tracking are maintained in process memory.
- The prototype does not provide distributed replay protection or persistent shared state.
- The concurrency tests validate specific tested scenarios; they do not establish universal exactly-once execution guarantees.
- Performance measurements are from a local development environment and have not been validated under production workloads.

VoxGuard is an engineering prototype demonstrating safety enforcement, invariant testing, and auditability for AI voice-agent tool execution.

## 11. Challenge Submission

**Challenge:** Yubi Engineering Campus Challenge
**Problem:** Problem 4 - AI Voice Agent Safety & Invariant Verification

See `SUBMISSION.md` for the detailed solution approach, architecture, invariants, benchmarks, trade-offs, and AI assistance disclosure.
