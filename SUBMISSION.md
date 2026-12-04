# Yubi Engineering Campus Challenge - Technical Submission



**Project:** VoxGuard - AI Voice Agent Safety & Invariant Verification

**Problem Statement:** Problem 4

**Participant:** Tanisha Likhitkar

**Institution:** VIT Bhopal University

**Roll Number:** 23BCE11785



## 1. Problem Definition



AI voice agents can invoke tools to perform sensitive operations. An agent-generated request should not automatically be trusted: it may lack authorization, explicit user confirmation, valid arguments, or correct event ordering. VoxGuard addresses this risk by introducing an independent verification gateway between an AI agent and protected tools.



## 2. Solution Approach with Use Case



VoxGuard evaluates each incoming action before execution. For example, when a voice agent requests a simulated money transfer, the gateway checks authentication, explicit user confirmation, the `money:transfer` permission scope, required arguments, and event risk indicators. Invalid, unauthorized, replayed, or high-risk requests are blocked. Approved requests reach a protected executor.



All tool operations are simulated; no real financial transaction is performed.



## 3. User Interface Design



A browser-based dashboard provides a monitoring interface for the prototype. It displays security summaries, allowed and blocked actions, execution information, benchmark data, and recent audit activity. The dashboard obtains information through local HTTP endpoints serving JSON data.



## 4. System Architecture & Technical Approach



The implementation uses Python 3.12, Pydantic, Pytest, threading, JSON, and HTML/CSS/JavaScript.



The main components are:



- `models.py`: Defines validated event, authorization, and action models.

- `gateway.py`: Coordinates risk assessment, policy decisions, execution, and auditing.

- `policy.py`: Enforces authentication, confirmation, permission scopes, and required arguments.

- `risk.py`: Detects duplicate event IDs, invalid sequence ordering, and repeated failed attempts.

- `tools.py`: Restricts protected execution through a gateway-controlled capability token.

- `audit.py`: Records decisions and execution outcomes.



The gateway assesses risk before allowing an action to reach the protected executor.



## 5. Invariants, Concurrency & Edge Conditions



The implementation enforces these safety conditions:



- Unauthenticated actions cannot execute.

- Actions without explicit user confirmation cannot execute.

- Required permission scopes must be present.

- Required arguments must be supplied; transfer amounts must be numeric and positive.

- Duplicate event IDs and non-increasing conversation sequence numbers are blocked.

- High-risk activity, including repeated failed attempts, is blocked.

- Protected execution requires the gateway's capability token.

- Allowed and blocked decisions are recorded in the audit log.



Locks protect shared state inside the risk detector, executor, and audit logger. Tests cover concurrent processing and concurrent replay attempts. However, the entire gateway operation is not one atomic distributed transaction. Replay tracking is process-local, so distributed exactly-once execution is not claimed.



## 6. Empirical Benchmarks & Performance Metrics


The automated test suite contains 35 tests across unit, integration, adversarial, and concurrency categories. The latest run passed all 35 tests in 1.17 seconds.

A local benchmark processed 5,000 events at each worker configuration:

| Workers | Throughput (events/sec) | Average (ms) | Median (ms) | P95 (ms) |
|---:|---:|---:|---:|---:|
| 1 | 15,547.56 | 0.0450 | 0.0210 | 0.0562 |
| 2 | 6,831.13 | 0.2317 | 0.0362 | 0.5071 |
| 4 | 4,260.39 | 0.8423 | 0.9762 | 1.1038 |
| 8 | 3,627.41 | 1.9886 | 2.0193 | 2.4438 |

Every run recorded 5,000 executions and 5,000 audit records, with zero blocked events. Throughput decreased as worker count increased, suggesting synchronization and scheduling overhead outweighed parallelism benefits for this workload. These are single-run local prototype measurements, not production capacity guarantees. Hardware specifications and repeated statistical trials were not recorded.



## 7. Trade-Off Analysis & Scalability Limits



The prototype prioritizes explicit policy enforcement, traceability, and understandable component boundaries over distributed scalability. In-memory replay tracking is simple but does not persist across restarts or coordinate multiple instances. Thread locks protect individual components but do not make the complete processing lifecycle atomic. The dashboard and tool integrations are demonstration-level implementations. Production deployment would require persistent shared state, stronger identity and authorization infrastructure, transactional execution controls, and load testing.



## 8. AI Assistance Audit Log



ChatGPT was used as an AI development assistant for architecture discussions, implementation guidance, debugging support, test-related reasoning, and documentation preparation.



The participant ran the project locally, executed the automated tests and benchmarks, verified dashboard behavior, and reviewed the implementation and outputs.



Claude was not used in developing this submission. No other AI coding assistant is claimed.
