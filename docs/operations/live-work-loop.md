# Live Work for YONC and Livechat

The Livechat Gemini broker routes Project Graph intent to the Hermes Orchestrator.
YONC owns Actions, scope fields, Daily focus, and reviewed deliveries. The UuMA
control plane owns Task and Run records. The A2A node starts the approved worker
and persists the transport receipt under the Run identity and execution epoch.

The implementation uses the separation between a voice connection and a durable
task described in [Hermes Live Voice architecture](https://github.com/bielcarpi/hermes-live-voice/blob/main/docs/architecture.md).
Grant and review rules remain those in [YONC Action assignments](../yonc-action-assignments.md).

## Setup

- Use the existing YONC and UuMA owners with their configured server-side
  `YONC_API_URL` and `YONC_ORCHESTRATOR_TOKEN`. The UuMA control endpoint exposes
  `/control/live-work` to authenticated control clients. A remote Orchestrator's
  Control MCP uses that endpoint so only the control-plane owner links Graph
  review evidence to a Run. The usual trusted A2A registration and agent
  credentials apply.
- Set `UUMA_LIVE_WORK_RELAY=1` in the UuMA control service to reconcile
  completed Live Work Runs into Graph reviews while the call is closed.
- Load the updated UuMA Control MCP and Orchestrator prompt. Set
  `UUMA_LIVE_WORK_ENABLED=1` in the Gemini Live broker process environment to
  enable the Normal voice session instructions on the next call.
- Keep `YONC_USER_REVIEW_TOKEN_FILE` in the trusted human review environment.
  The voice broker and Agent profiles use their existing credentials.

## Identity and route boundary

The current development [Live Work API](../../src/uuma/live_work_api.py) gives the special
`livechat-yonc` identity direct access only to `POST /control/live-work/scope`,
`POST /control/live-work/plan`, and `POST /control/live-work/assignments/{assignment_id}/dispatch`.
It rejects that identity on the other Live Work routes. The broader operations described below,
including snapshot, focus, physical wait, note and completion, use the authenticated control path
or the [Orchestrator Control MCP](../../src/uuma/mcp_control.py), which requires the Orchestrator
profile. A voice request routed to the Orchestrator is not the same authorization as a direct
request using the voice identity. Check the actual deployed versions and credentials before
concluding that a particular voice flow is available; do not grant the voice identity wider access
merely to make a flow work.

## Run a work session

1. Use a leaf `ACTION` with Objective (Graph description), start cue, and
   acceptance condition (`done_when`). For incomplete scope, Live Work can read
   the missing fields and save the user's confirmed wording at the read Graph
   version. Once an assignment exists, its scope and acceptance target are
   bound to its captured Action context.
2. Ask "What should I do now?" or choose an Action in Daily. The recommendation
   reads the same Daily focus revision. It filters completed, blocked, parked,
   and context-incompatible tasks and prefers the active Action, then scoped
   work and the portfolio priority. It ranks by deadline within that priority.
3. Choose an existing user-approved allocation. Live Work links it to a
   durable UuMA Task and uses one deterministic Run identity for the dispatch
   round. Newly prepared Tasks include the captured Scope in the worker objective.
   Repeated sends use the same A2A identity and transport receipt. An
   ambiguous send stays on that same Run for reconciliation. An accepted send
   releases the corresponding Daily focus so the next read can offer another
   Action.
4. For a physical wait, record the exact wake-up time and a note. A
   `check_waits` entry appears on the next refresh after the wake-up time.
   The user confirms the physical result or clears the wait to continue. A
   completion report records the user's note against the exact Action.
5. Ask about waiting work on a later turn or after reconnecting. Live Work
   reconciles current worker results into the YONC review list on refresh and
   also runs that reconciliation between calls when the relay is enabled. A human reviewer
   can read the exact delivery with `python -m uuma.live_work_review ASSIGNMENT_ID`.
   To record a decision, give that command the exact `--delivery-id`,
   `--result-digest`, `--decision`, `--note`, and a stable `--operation-id`.
   The next Live Work read reconciles the Graph acceptance back to UuMA.

The first version uses existing L4 Actions. An optional `live_chain` Action tag
sets the workstream identity. Otherwise it uses the first branch under the root.
An optional `live_mode` tag sets `VOICE_ONLY`, `AT_DESK`, `ON_SITE`, or `ANY`.
An unlabelled Action uses `ANY`. A managed allocation selects the AI Worker
route. An unallocated Action defaults to human execution. An Action with
`live_executor=AGENT_VERBAL` can receive a spoken note via the Daily outline
with a stable operation ID and Graph version.

Voice turns fetch shared state on demand. The acceptance screen, background
completion push, immediate voice context injection from project-only clicks,
and expanded L5 hierarchy require separate integration and acceptance.
