# VoxGuard — System Architecture

## 1. Overview

VoxGuard is an independent safety and verification gateway positioned between an AI voice agent and the tools it requests to use.

Its purpose is to ensure that an agent-requested action is checked against authorization requirements, user confirmation, input constraints, and risk indicators before a protected tool is allowed to execute it.

The system is implemented in Python and organized into separate modules for event validation, policy enforcement, risk detection, protected execution, and audit logging.

## 2. High-Level Architecture

```mermaid
flowchart TD
    A[AI Voice Agent / Event Input] --> B[Event Validation]
    B --> C[Safety Gateway]
    C --> D[Risk Detector]
    D --> E{High Risk or Invalid Sequence?}
    E -->|Yes| G[Block Action]
    E -->|No| F[Policy Engine]
    F --> H{Policy Decision}
    H -->|Denied| G
    H -->|Allowed| I[Protected Tool Executor]
    I --> J[Simulated Tool Result]
    G --> K[Audit Logger]
    J --> K
    K --> L[JSON Audit Records]
```

The architecture separates the decision to authorize an action from the execution of that action. The protected executor does not independently trust the voice agent's request.

## 3. Component Responsibilities

### 3.1 Data Models — `models.py`

Defines the data structures used throughout the system.

- `ActionType` defines the supported action categories.
- `AuthorizationContext` contains authentication status, user confirmation, user identity, and permission scopes.
- `VoiceAgentEvent` represents an incoming event with an event ID, conversation ID, sequence number, timestamp, action, arguments, and authorization context.

Pydantic validation is used to enforce data constraints, reject unexpected fields, and validate assignment changes.

### 3.2 Safety Gateway — `gateway.py`

Acts as the central coordinator.

Its responsibilities include:

- Receiving validated events.
- Invoking risk assessment.
- Applying policy decisions.
- Blocking unsafe requests.
- Authorizing protected execution.
- Recording outcomes in the audit logger.

The gateway controls access to the protected executor through a private capability token.

### 3.3 Policy Engine — `policy.py`

Evaluates whether a requested action satisfies the system's authorization rules.

It checks:

- Whether the user is authenticated.
- Whether explicit user confirmation has been provided.
- Whether the required permission scope exists.
- Whether the action type is recognized.
- Whether required arguments are valid.

Each decision is associated with a policy rule identifier and an explanation.

### 3.4 Risk Detector — `risk.py`

Identifies potentially suspicious event patterns.

It checks for:

- Duplicate event IDs.
- Non-increasing sequence numbers within a conversation.
- Unauthenticated requests.
- Missing user confirmation.
- Repeated failed attempts.

Risk indicators are classified into LOW, MEDIUM, and HIGH levels. High-risk events are blocked by the gateway.

The detector maintains its tracking state in process memory and uses a lock to protect its internal state.

### 3.5 Protected Tool Executor — `tools.py`

Executes actions only when called with the gateway-controlled capability token.

It maintains a thread-safe execution counter.

All tool operations in this prototype are simulated. For example, a transfer request can produce a simulated result, but no actual money is transferred.

### 3.6 Audit Logger — `audit.py`

Maintains a record of action decisions and outcomes.

Audit records include:

- Event and conversation identifiers.
- Sequence number and action type.
- User identifier.
- Whether the action was allowed.
- Whether execution occurred.
- Policy or blocking rule identifier.
- Decision reason.
- Timestamp and risk indicators.

The logger supports JSON export and uses locking to protect its internal record collection.

## 4. Event Processing Lifecycle

1. An incoming event is represented using the `VoiceAgentEvent` data model.
2. The safety gateway receives the event.
3. The risk detector checks event history and suspicious patterns.
4. High-risk events and invalid sequence or replay conditions are blocked.
5. Events that pass those checks are evaluated by the policy engine.
6. If authorization requirements are not satisfied, the action is denied.
7. If the policy allows the action, the gateway invokes the protected executor using its private capability token.
8. The execution result or blocking decision is recorded in the audit logger.
9. Audit information can be exported and displayed through the dashboard.

## 5. Security Invariants

The implementation is designed around the following invariants:

| Invariant | Enforcement |
|---|---|
| Unauthenticated requests must not execute | Policy and risk checks |
| Required user confirmation must be present | Policy engine |
| Required permission scopes must be present | Policy engine |
| Invalid action arguments must be rejected | Data validation and policy engine |
| Duplicate events must not execute again | Risk detection |
| Invalid event ordering must be blocked | Sequence tracking |
| Protected execution requires gateway authorization | Capability token |
| Decisions must be auditable | Audit logger |

These invariants are exercised through automated unit, integration, adversarial, and concurrency tests.

## 6. Concurrency and State Management

Thread locks are used in the risk detector, protected executor, and audit logger to protect their respective shared state.

The concurrency tests exercise simultaneous event processing and concurrent replay attempts.

However, the complete gateway operation is not implemented as one distributed atomic transaction. The current design does not guarantee exactly-once execution across multiple processes or machines. Risk and replay state are maintained locally in memory.

## 7. Failure Handling

The system uses structured policy decisions and gateway results to distinguish allowed and blocked requests.

Invalid inputs are rejected during validation or policy evaluation. Failed authorization and detected risk conditions prevent protected execution. Audit records preserve the decision reason and outcome.

The dashboard exposes demonstration information through local HTTP endpoints for audit records, benchmark results, and health status.

## 8. Technology and Deployment Boundaries

The implementation uses Python 3.12, Pydantic, Pytest, Python threading, JSON, HTML, CSS, JavaScript, and the Python standard-library HTTP server.

The dashboard is intended for local demonstration. The current prototype does not implement distributed state, persistent transactional replay protection, real financial integrations, production authentication infrastructure, or production deployment controls.

VoxGuard demonstrates an independently enforced safety layer for AI-agent tool execution. Its security and performance claims are limited to the behavior verified by its implementation and tests.