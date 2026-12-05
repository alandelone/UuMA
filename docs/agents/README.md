# UuMA Agent Design Archive

Status: working design archive  
Last updated: 2026-10-28 (Librarian architecture and read-only MCP component added)

This directory consolidates agent design conversations and related project specifications into durable project documents. The files are design records, not verbatim transcripts: later decisions override earlier proposals, accepted boundaries are separated from open questions, and each document records its sources. The diagram, table and implementation-status claims below describe the 2026-10-28 baseline, not today's deployment. For example, Librarian has later deployment records; consult its [dated implementation status](../operations/librarian-implementation-status.md) and verify the running service.

## Historical design map (2026-10-28)

For current source ownership and deployment checks, use the
[agent development and release runbook](../operations/agent-development-and-release.md).

```text
User / Live Interface
        |
        v
Hermes original profile (Orchestrator / Commander)
        |
        +-- Brainstormer
        +-- Scholar
        +-- Wisdom-Oldman
        +-- Yonc (Project Management / Graph Project System)
        +-- Librarian (server-side archive design; read-only MCP component tested)
        +-- 锻造Lab_Bot (Physical Lab & Engineering Memory)
        |    +-- forge_lab_skillset
        |    +-- Procurement (sub-capability / sourcing)
        |    +-- Notion (external raw worklog SoT)
        |    +-- eschematic-bridge (controlled integration)
        |            ^
        |            | (read-only / proposals)
        +-- eSchematic (Design Intent Authority & EDA)
        |    +-- eSchematic_skillset
        |
        +-- CopyCat MCP
             computer-observation and replay capabilities
```

The original Hermes agent is the orchestrator. It routes work, monitors specialized agents, coordinates results, and owns computer-control policy. 

The two primary engineering domain authorities are:
1. **`eSchematic`**: Owns component catalog specifications, schematic design, design BOMs, and immutable design revisions.
2. **`锻造Lab_Bot`**: Owns physical inventory, purchase lots, build execution, as-built configuration, commissioning, failure logs, and derived candidate engineering lessons.

Integration between physical lab operations and electronic design occurs through the controlled **`eschematic-bridge`**, guaranteeing that `forge-lab-bot` can consume immutable design manifests and propose design feedback without directly mutating eSchematic's authoritative design store.

The Live Interface at `C:\Users\Alandelone\CodeSpace_Local\livechat_agent` is an optional client surface. It may connect by text or voice to the orchestrator or directly to an agent, but it is not the architectural center of UuMA.

## Documents

| Document | System role | Canonical source conversation |
|---|---|---|
| [Wisdom-Oldman](./wisdom-oldman.md) | Long-term knowledge discovery, formation, maintenance, and retrieval | [shared design conversation](https://chatgpt.com/share/6a9015ad-2ee8-83ec-a155-3d9844ffecb6) |
| [Scholar](./scholar.md) | User-directed scientific research lifecycle through RSTV4 | `chatgpt-conversation://6a8da0b9-3674-83ec-af3a-90b65e17ffcc` |
| [锻造Lab_Bot](./forge-lab-bot.md) | Hardware lab operations, inventory, build traceability, procurement, and engineering lessons | `chatgpt-conversation://6a8d3f19-c4c4-83ec-8342-bbd5d823e0a3` |
| [Brainstormer](./brainstormer.md) | Persistent reasoning partner that explores, challenges, converges, and turns discussion into build-ready artifacts | `chatgpt-conversation://6a87c452-df88-83ec-ad5d-661a9d73e337` |
| [Honc](./honc.md) | Daily execution, focus rounds, habit tracking, and verified Graph leaf-Action completion | `honc-execution` MCP and `docs/plans/honc-*` |
| [Yonc](./yonc.md) | Project management, proactive decomposition, capability-informed assignment proposals, and progress review | User clarification 2026-09-26 and linked Yonc design documents |
| [Librarian](./librarian.md) | Server-side archive design for agent records and two-Windows history/project files; 2026-10-28 baseline had a tested read-only MCP component and pending collection/deployment; see [later deployment history](../operations/librarian-implementation-status.md) | [Agent memory discussion](https://chatgpt.com/c/6ae14601-5608-83ec-ae5a-b6a5af1fee39) and combined user review 2026-10-28 |
| [Multi-Agent Logic Graphs](../logic-graphs.md) | Historical V1 orchestration, decision trees, and profile workflows; roster and data paths require current verification | Architecture & Implementation baseline |

### Dated reviews, recovery logs, and precursor records

- [Library — historical discussion baseline](./library.md): precursor record before the 2026-10-28 rename to `Librarian`.
- [Forge Journal and LAB_BOT responsibilities](./forge-lab-bot-journal.md): 2026-09-23 Notion journal and synchronization boundary.
- [Wisdom-Oldman behavior review (2026-09-24)](./wisdom-oldman-performance-review-2026-09-24.md),
  [Telegram runtime verification (2026-09-26)](./wisdom-telegram-runtime-verification-2026-09-26.md),
  and [conversation and research recovery (2026-10-02)](./wisdom-conversation-recovery-2026-10-02.md):
  dated pre-cutover diagnostics and fixes; see the [distributed cutover](../operations/distributed-cutover-20261022.md)
  and [release runbook](../operations/agent-development-and-release.md) for later ownership.

## Naming decisions

- `Wisdom-Oldman` is the canonical name. Earlier voice-transcription variants are not system names.
- `锻造Lab_Bot` is the canonical system and display name. `forge-lab-bot.md` is only its ASCII file slug.
- `Scholar` is the customized agent name. Its source discussion sometimes used `Researcher` as the role description.
- `Brainstormer` remains the canonical name even though its function is broader than idea generation.
- `Librarian` is the canonical name accepted on 2026-10-28; `Library` is the historical name. At that baseline its read-only MCP component was isolated-tested and collection and deployment were pending. See [later deployment history](../operations/librarian-implementation-status.md); verify live status separately.

## Cross-system ownership

The specialist profiles have distinct ownership and collaboration responsibilities.

| Concern | Owner |
|---|---|
| Routing, monitoring, delegation, final coordination | Hermes Orchestrator |
| Discussion state, assumptions, decisions, design convergence | Brainstormer |
| User project graph management, decomposition, assignment proposals, and progress review | Yonc; accepted project state belongs to the Yonc backend |
| Project memory archive, cross-computer backup coverage, provenance, and contextual retrieval | Librarian; existing project and domain authorities retain ownership; production integration was pending at the 2026-10-28 baseline |
| Scientific questions, methods, experiments, claims, publication lifecycle | Scholar |
| Reusable world/domain knowledge, evidence map, knowledge gaps | Wisdom-Oldman |
| Component definitions, schematics, design BOMs, design revisions | eSchematic |
| Physical inventory, builds, as-built state, commissioning, lab lessons | 锻造Lab_Bot |
| Raw engineer worklogs and Lab Journal notes | Notion |
| Sourcing search, vendor quote comparison | Procurement (Lab_Bot capability) |
| Learned observation and replay actions | CopyCat MCP |

Other-agent output is input or evidence, not truth by default. Every receiving agent keeps its own judgment and references the source rather than silently copying the source system's entire state.

## Documentation rule

These documents record product and architecture decisions. Hermes profile implementation should later be split by nature:

```text
SOUL.md     stable identity and invariant behavior
Skills      reusable procedures and methods
MCP/tools   executable capabilities and integrations
AGENTS.md   project-specific operating instructions
Backend     domain truth and durable structured state
Runtime     current run/session progress
```

Conversation history remains provenance. These records preserve the design baseline at their
recorded dates; reconcile later decisions, current source and live service state before acting.
