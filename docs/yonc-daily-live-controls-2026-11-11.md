# Daily live controls, parent labels and note input

> **Later note-control change:** The independent Step / note button described in this release
> was subsequently replaced by the title-tail control in the [project-tree update](yonc-daily-project-tree-2026-11-11.md).
> Verify the current [Daily frontend source](../../yonc-graph/graph_app/frontend/src/DailyView.tsx)
> and deployed release before treating either dated design as current UI.

The user requested live Daily changes: return Activity to its live line every ten minutes, remove planning-time controls and inherited-date descriptions from Daily, show each L4's L2/L3, and fix Enter losing focus instead of opening a note.

The candidate adds a ten-minute follower that centers the current time within the actual Activity viewport below the sticky header. It retains zoom and full-day behavior. Hidden tabs catch up when visible; editing and pointer interactions defer a due return. L2/L3 tags sit on each card's upper border, with L3 emphasized, in either task-type or project grouping. Daily no longer shows Plan time, plan overlays or From-project date text. Saved schedules and parent-date filtering remain unchanged.

The live input bug was reproduced: starting Focus disabled its header button, leaving focus on BODY, so Enter could not reach the note editor. The fix keeps the header focusable during the request, guards repeated activity clicks, and adds an independent Step / note button. Enter creates and focuses the next row, Tab still nests a note, and IME composition confirmation does not create a row. Pending focus is retained until the new editor is actually mounted. Existing autosave and graph conflict checks are preserved.

112 frontend tests and TypeScript/Vite build passed. Browser testing reproduced the original focus loss, verified continuous Chinese/English and nested notes, independent note entry without changing active Focus, autosave/reload persistence, and all 50 tasks' parent labels under both groupings. A ten-minute browser virtual-time test returned Activity from scrollTop 0 to the visible live line; editing deferred that return and leaving the editor resumed it. That isolated clock tab was closed afterward. A fresh real-clock screenshot is saved in the task receipts.

This is a frontend-only release based on the exact published inherited-schedule snapshot. All Python/backend files match the baseline. A server staging copy verified all 28 database tables unchanged and the active manual Daily Focus record preserved across the native application startup/read/shutdown contract. Actual agent assignments must remain idle; an active manual Daily interval is preserved, not cancelled or restarted. Publication uses a consistent backup and checks the same active record after restart.

Package SHA256: `6519f4204e86301a4b40643c6d62f9e01efc95cf0e2236a6629d9f6516cdc21c`.

Receipts: `.uuma-local/yonc-daily-live-20261111/`. The user requested direct live changes, authorizing the scoped YONC Graph update. Published 2026-11-11 16:03 UTC+08, source `/home/alandelone/.local/share/uuma/production/yonc/releases/daily-live-20261111-6519f4204e86/source`. Only `uuma-yonc-graph.service` restarted (PID 555533 → 561489); the same active manual Focus and Daily interval IDs and start times remain open. Independent health, Daily and HTML/asset HTTP checks passed. All 28 tables match the consistent publication backup; graph version remains 510, with 953 nodes, 899 edges and 50 available L4s at publication. No business-data update, migration or timing reset occurred.

Backup `/home/alandelone/.local/share/uuma/production/yonc/releases/daily-live-20261111-6519f4204e86/backup-20261111T080314Z/project_graph.sqlite3`, SHA256 `93a252ec8f945e86840f08ef0bf9519aeefda4e14296015ce94cf33462ff6091`. Code rollback may restore the earlier unit/environment references; never replace later user writes with an old backup. Both task-owned local preview processes were stopped after checking their exact PIDs/command lines; fixtures, browser evidence and earlier package remain as evidence. The live browser needs a normal refresh to load the new bundle. No Notion writes, research/model runs, schema/dependency changes, other service restarts or mission-gate approval.
