# KOL

**KOL** is a modular, local-first multi-agent orchestration system.

## Initial architecture

- **Group A**: global coordinator; delegates work to Groups B and C.
- **Group B / C**: independent sub-orchestrators with configurable simulated specialists.
- **Shared memory**: explicitly published context accessible according to group permissions.
- **Hybrid scheduling**: parallel, sequential and conditional task execution.
- **Local transport**: asynchronous in-process message bus. No external service is required.

## Orchestration flows

- **Parallel**: A sends independent tasks to B and C, then collects both results.
- **Sequential**: A sends a task to B and waits for its RESULT; A then sends C a task containing B's result as `previous_result`; C returns the final RESULT to A.
- **Conditional**: A runs B first and evaluates a decision rule against B's result. If true, A delegates to C with B's result as context; if false, C is skipped and B's result is final. The caller supplies the rule to `delegate_conditional(objective, condition)`.

## Configurable simulated agents

Groups B and C accept an optional `SimulatedAgentConfig` independently:

```python
from kol.groups.agent import SimulatedAgentConfig
from kol.groups.group_b import GroupBOrchestrator

group_b = GroupBOrchestrator(
    bus,
    SimulatedAgentConfig(
        role="auditor",
        instructions="Buscar riesgos operativos",
        response_prefix="Auditoría completada",
    ),
)
```

The configuration controls the agent role, its task instructions and the prefix used in its generated summary. Omitting it loads each group's default profile. These are deterministic simulated agents, not language-model agents.

## Requirements

- Python 3.11+
- No third-party runtime dependencies in the initial prototype.

## Run

From the repository root:

```bash
python -m kol
```

Run tests:

```bash
python -m unittest discover -s tests -v
```

## Current scope

This first milestone uses simulated agents to validate orchestration, messaging, permissions and memory. Model-provider integrations, network transports and persistent database storage are intentionally deferred.

## Message protocol

Every message has a protocol version, message ID, task ID, sender, receiver, type, execution mode, timestamp, payload and status. See `kol/shared/schemas/message.py`.

## Security model

Each group authorizes actions within its own permissions. Group A controls global delegation but cannot bypass a receiving group's local policy. Shared-memory reads and writes are permission-checked.
