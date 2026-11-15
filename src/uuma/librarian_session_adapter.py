"""Session Card Extractor and Adapter for Conversational Sources (Antigravity & Codex).

Extracts coherent, user-centric Session Cards grouped by work session, focusing on:
1. User Voice: The user's explicit goals, instructions, and constraints ("我要的是什么").
2. Resolution & Outcomes: What was achieved, fixed, or modified ("做到什么，解决了什么").
3. Contextual Grouping: Project identification, domain classification, and grounded evidence.
"""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from .librarian_adapter_base import (
    CandidateEvidence,
    CandidateRecord,
    MemoryCategory,
    PrivacyTier,
)


@dataclass(frozen=True)
class SessionCardData:
    """Structured representation of an extracted conversational session card."""

    session_id: str
    source_id: str
    project: str
    category: MemoryCategory
    sub_category: str
    title: str
    summary: str
    full_content: str
    initial_goal: str
    user_prompts: list[str]
    resolution_snippet: str
    tools_used: list[str]
    touched_files: list[str]
    started_at: str
    ended_at: str
    user_quote: str
    assistant_quote: str
    raw_corpus: str = ""


def clean_user_text(raw: str) -> str:
    """Clean XML envelopes, system prompts, and metadata tags from user prompt."""
    text = re.sub(r"<USER_SETTINGS_CHANGE>.*?</USER_SETTINGS_CHANGE>", "", raw, flags=re.DOTALL)
    text = re.sub(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", "", text, flags=re.DOTALL)
    match = re.search(r"<USER_REQUEST>(.*?)</USER_REQUEST>", text, flags=re.DOTALL)
    if match:
        text = match.group(1)
    text = re.sub(r"<[^>]+>", "", text)
    return text.strip()


def detect_project(paths: list[str], text_corpus: str = "") -> str:
    """Detect primary project from touched files and text corpus."""
    joined = (" ".join(paths) + " " + text_corpus).lower()
    if "uuma" in joined:
        return "UuMA"
    if any(k in joined for k in ("rstv4", "scholar", "fieldkg", "concept")):
        return "Scholar / RSTV4"
    if "yonc" in joined:
        return "Yonc"
    if any(k in joined for k in ("forge", "hardware-lab", "printer-vcore", "printer-btt")):
        return "Forge"
    if "wisdom" in joined:
        return "Wisdom"
    if "honc" in joined:
        return "Honc"
    if "hermes" in joined:
        return "Hermes"
    return "General System"


def classify_session_category(
    user_prompts: list[str],
    assistant_texts: list[str],
) -> tuple[MemoryCategory, str]:
    """Classify the session into a semantic MemoryCategory and descriptive sub-category."""
    text = (" ".join(user_prompts) + " " + " ".join(assistant_texts)).lower()

    if any(k in text for k in (
        "check", "报错", "满", "no space", "fail", "error", "修复", "崩溃",
        "bug", "crash", "fix", "issue", "debug", "troubleshoot",
    )):
        return "Experience", "Troubleshooting & Operations"

    if any(k in text for k in (
        "架构", "设计", "讨论", "design", "architecture", "方案",
        "rfc", "adr", "trade-off", "decision", "model",
    )):
        return "Decision", "Architecture & Decision"

    if any(k in text for k in (
        "发布", "上线", "deploy", "publish", "release", "tag", "ci/cd",
    )):
        return "Work & Artifacts", "Release & Deployment"

    if any(k in text for k in (
        "写", "开发", "implement", "feature", "增加", "feat",
        "test", "build", "refactor",
    )):
        return "Work & Artifacts", "Feature Development"

    return "History", "General Inquiry"


def extract_paths_from_text(text: str) -> list[str]:
    """Extract Windows or Unix file paths from arbitrary text or arguments."""
    patterns = [
        r"[A-Za-z]:\\[A-Za-z0-9_.\-\\]+",
        r"/(?:home|mnt|var|tmp|etc|usr|opt)/[A-Za-z0-9_.\-/]+",
    ]
    found = []
    for pat in patterns:
        for match in re.findall(pat, text):
            # Exclude very short or generic strings
            if len(match) > 6 and not match.endswith((".", "\\", "/")):
                found.append(match)
    return found


def parse_antigravity_session_data(
    content: str,
    session_id: str = "unknown",
) -> SessionCardData | None:
    """Parse Antigravity transcript JSONL content into coherent session card data."""
    user_requests: list[str] = []
    assistant_texts: list[str] = []
    touched_files: set[str] = set()
    tools_invoked: set[str] = set()
    first_time = ""
    last_time = ""
    first_raw_user_line = ""
    last_raw_assistant_line = ""

    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    for line in lines:
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        created_at = entry.get("created_at", "")
        if not first_time and created_at:
            first_time = created_at
        if created_at:
            last_time = created_at

        entry_type = entry.get("type")
        source = entry.get("source")
        raw_msg = entry.get("content", "")

        if entry_type == "USER_INPUT" and source == "USER_EXPLICIT":
            clean = clean_user_text(raw_msg)
            if clean and clean not in user_requests:
                user_requests.append(clean)
                if not first_raw_user_line:
                    # Keep a clean verbatim line for exact evidence quote
                    lines_in_clean = [l.strip() for l in clean.splitlines() if len(l.strip()) >= 5]
                    first_raw_user_line = lines_in_clean[0] if lines_in_clean else clean[:80]

        elif entry_type == "PLANNER_RESPONSE" and source == "MODEL":
            if raw_msg:
                assistant_texts.append(raw_msg)
                clean_lines = [
                    l.strip() for l in raw_msg.splitlines()
                    if l.strip() and not l.strip().startswith(("#", "```", "-"))
                    and len(l.strip()) >= 10
                ]
                if clean_lines:
                    last_raw_assistant_line = clean_lines[-1]

            for call in entry.get("tool_calls", []):
                tname = call.get("name", "")
                if tname:
                    tools_invoked.add(tname)
                args = call.get("args", {})
                for v in args.values():
                    if isinstance(v, str):
                        for p in extract_paths_from_text(v):
                            touched_files.add(p)

    if not user_requests:
        return None

    # Derive initial goal
    first_prompt_lines = [l.strip() for l in user_requests[0].splitlines() if l.strip()]
    initial_goal = first_prompt_lines[0] if first_prompt_lines else "General Session Task"
    if len(initial_goal) > 120:
        initial_goal = initial_goal[:117] + "..."

    # Derive resolution snippet
    resolution_snippet = "Session completed."
    if assistant_texts:
        last_resp = assistant_texts[-1]
        cleaned_resp = re.sub(r"```.*?```", "[Code Snippet]", last_resp, flags=re.DOTALL)
        candidate_lines = [
            l.strip() for l in cleaned_resp.splitlines()
            if l.strip() and not l.strip().startswith("#")
        ]
        if candidate_lines:
            resolution_snippet = "\n".join(candidate_lines[:4])
            if len(resolution_snippet) > 400:
                resolution_snippet = resolution_snippet[:397] + "..."

    # Detect project & classify category
    all_paths = sorted(touched_files)
    project = detect_project(all_paths, " ".join(user_requests))
    category, sub_cat = classify_session_category(user_requests, assistant_texts)

    title = f"[{project}] {sub_cat}: {initial_goal}"
    summary = f"User: {initial_goal} -> Outcome: {resolution_snippet.splitlines()[0]}"
    if len(summary) > 240:
        summary = summary[:237] + "..."

    # Format structured full_content
    prompts_md = "\n".join(f"{i+1}. {p}" for i, p in enumerate(user_requests[:6]))
    if len(user_requests) > 6:
        prompts_md += f"\n*(+ {len(user_requests) - 6} additional turns)*"

    files_md = "\n".join(f"- `{f}`" for f in all_paths[:8]) if all_paths else "- *(None recorded)*"
    tools_str = ", ".join(f"`{t}`" for t in sorted(tools_invoked)) if tools_invoked else "None"

    full_content = (
        f"### 用户诉求 (User Voice)\n"
        f"- **核心目标**: {initial_goal}\n"
        f"- **关键指令与历程**:\n{prompts_md}\n\n"
        f"### 解决结果与产出 (Resolution & Outcomes)\n"
        f"- **结论与方案**:\n{resolution_snippet}\n"
        f"- **涉及项目**: {project}\n"
        f"- **会话分类**: {sub_cat} ({category})\n"
        f"- **关键路径/文件**:\n{files_md}\n"
        f"- **调用工具**: {tools_str}\n\n"
        f"### 会话元信息 (Session Info)\n"
        f"- **会话标识**: `{session_id}`\n"
        f"- **时间范围**: {first_time or 'N/A'} ~ {last_time or 'N/A'}\n"
        f"- **用户交互**: 共 {len(user_requests)} 轮明确输入\n"
    )

    user_quote = first_raw_user_line or initial_goal
    assistant_quote = last_raw_assistant_line or resolution_snippet.splitlines()[0]

    return SessionCardData(
        session_id=session_id,
        source_id="antigravity-core",
        project=project,
        category=category,
        sub_category=sub_cat,
        title=title,
        summary=summary,
        full_content=full_content,
        initial_goal=initial_goal,
        user_prompts=user_requests,
        resolution_snippet=resolution_snippet,
        tools_used=sorted(tools_invoked),
        touched_files=all_paths,
        started_at=first_time,
        ended_at=last_time,
        user_quote=user_quote,
        assistant_quote=assistant_quote,
        raw_corpus=content,
    )


def _is_genuine_codex_user_text(text: str) -> bool:
    """Filter out Codex harness preludes, instructions, annotations, and UI state."""
    t = text.strip()
    if not t or len(t) < 3:
        return False
    if t.startswith("# AGENTS.md") or "<INSTRUCTIONS>" in t or "<!-- CODEGRAPH" in t:
        return False
    if t.startswith("<environment_context>") or "<external_codex_apps" in t:
        return False
    disallowed_prefixes = (
        "## Referenced ChatGPT conversation",
        "# Response annotations:",
        "# Applications mentioned by the user:",
    )
    return not t.startswith(disallowed_prefixes)


def parse_codex_session_data(
    content: str,
    session_id: str = "unknown",
) -> SessionCardData | None:
    """Parse Codex rollout JSONL content into coherent session card data."""
    user_requests: list[str] = []
    assistant_texts: list[str] = []
    touched_files: set[str] = set()
    tools_invoked: set[str] = set()
    first_time = ""
    last_time = ""
    first_raw_user_line = ""
    last_raw_assistant_line = ""
    detected_sid = session_id

    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    for line in lines:
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        etype = entry.get("type", "")
        payload = entry.get("payload", {})
        timestamp = entry.get("timestamp", "")
        if not first_time and timestamp:
            first_time = timestamp
        if timestamp:
            last_time = timestamp

        if etype == "session_meta":
            sid = payload.get("session_id")
            if sid:
                detected_sid = str(sid)
            cwd = payload.get("cwd", "")
            if cwd:
                touched_files.add(cwd)

        elif etype == "user_msg":
            text = payload.get("text", "").strip()
            if text and _is_genuine_codex_user_text(text) and text not in user_requests:
                user_requests.append(text)
                if not first_raw_user_line:
                    first_raw_user_line = text.splitlines()[0] if text.splitlines() else text[:80]

        elif etype == "agent_msg":
            text = payload.get("text", "").strip()
            if text:
                assistant_texts.append(text)
                clean_lines = [
                    l.strip() for l in text.splitlines()
                    if l.strip() and not l.strip().startswith(("#", "```")) and len(l.strip()) >= 8
                ]
                if clean_lines:
                    last_raw_assistant_line = clean_lines[-1]

        elif etype == "response_item":
            item_type = payload.get("type", "")
            if item_type == "message":
                role = payload.get("role", "")
                c_items = payload.get("content", [])
                msg_text = ""
                if isinstance(c_items, list):
                    msg_text = "\n".join(
                        c.get("text", "") for c in c_items if isinstance(c, dict) and "text" in c
                    ).strip()
                elif isinstance(c_items, str):
                    msg_text = c_items.strip()

                if role == "user" and msg_text and _is_genuine_codex_user_text(msg_text) and msg_text not in user_requests:
                    user_requests.append(msg_text)
                    if not first_raw_user_line:
                        first_raw_user_line = (
                            msg_text.splitlines()[0] if msg_text.splitlines() else msg_text[:80]
                        )
                elif role == "assistant" and msg_text:
                    assistant_texts.append(msg_text)
                    clean_lines = [
                        l.strip() for l in msg_text.splitlines()
                        if l.strip() and not l.strip().startswith(("#", "```"))
                    ]
                    if clean_lines:
                        last_raw_assistant_line = clean_lines[-1]

            elif item_type in ("function_call", "tool_call"):
                call_name = payload.get("name", "")
                if call_name:
                    tools_invoked.add(call_name)
                args_str = json.dumps(payload.get("arguments", {}))
                for p in extract_paths_from_text(args_str):
                    touched_files.add(p)

    if not user_requests:
        return None

    first_prompt_lines = [l.strip() for l in user_requests[0].splitlines() if l.strip()]
    initial_goal = first_prompt_lines[0] if first_prompt_lines else "Codex Task"
    if len(initial_goal) > 120:
        initial_goal = initial_goal[:117] + "..."

    resolution_snippet = "Completed."
    if assistant_texts:
        candidate_lines = [
            l.strip() for l in assistant_texts[-1].splitlines()
            if l.strip() and not l.strip().startswith("#")
        ]
        if candidate_lines:
            resolution_snippet = "\n".join(candidate_lines[:4])
            if len(resolution_snippet) > 400:
                resolution_snippet = resolution_snippet[:397] + "..."

    all_paths = sorted(touched_files)
    project = detect_project(all_paths, " ".join(user_requests))
    category, sub_cat = classify_session_category(user_requests, assistant_texts)

    title = f"[{project}] {sub_cat}: {initial_goal}"
    summary = f"User: {initial_goal} -> Outcome: {resolution_snippet.splitlines()[0]}"
    if len(summary) > 240:
        summary = summary[:237] + "..."

    prompts_md = "\n".join(f"{i+1}. {p}" for i, p in enumerate(user_requests[:6]))
    if len(user_requests) > 6:
        prompts_md += f"\n*(+ {len(user_requests) - 6} additional turns)*"

    files_md = "\n".join(f"- `{f}`" for f in all_paths[:8]) if all_paths else "- *(None recorded)*"
    tools_str = ", ".join(f"`{t}`" for t in sorted(tools_invoked)) if tools_invoked else "None"

    full_content = (
        f"### 用户诉求 (User Voice)\n"
        f"- **核心目标**: {initial_goal}\n"
        f"- **关键指令与历程**:\n{prompts_md}\n\n"
        f"### 解决结果与产出 (Resolution & Outcomes)\n"
        f"- **结论与方案**:\n{resolution_snippet}\n"
        f"- **涉及项目**: {project}\n"
        f"- **会话分类**: {sub_cat} ({category})\n"
        f"- **关键路径/文件**:\n{files_md}\n"
        f"- **调用工具**: {tools_str}\n\n"
        f"### 会话元信息 (Session Info)\n"
        f"- **会话标识**: `{detected_sid}`\n"
        f"- **时间范围**: {first_time or 'N/A'} ~ {last_time or 'N/A'}\n"
        f"- **用户交互**: 共 {len(user_requests)} 轮明确输入\n"
    )

    user_quote = first_raw_user_line or initial_goal
    assistant_quote = last_raw_assistant_line or resolution_snippet.splitlines()[0]

    return SessionCardData(
        session_id=detected_sid,
        source_id="codex-sessions",
        project=project,
        category=category,
        sub_category=sub_cat,
        title=title,
        summary=summary,
        full_content=full_content,
        initial_goal=initial_goal,
        user_prompts=user_requests,
        resolution_snippet=resolution_snippet,
        tools_used=sorted(tools_invoked),
        touched_files=all_paths,
        started_at=first_time,
        ended_at=last_time,
        user_quote=user_quote,
        assistant_quote=assistant_quote,
        raw_corpus=content,
    )


def _is_quote_in_corpus(quote: str, corpus: str) -> bool:
    """Check if quote exists in corpus in literal, whitespace-normalized, or JSON-escaped form."""
    if not quote or len(quote.strip()) < 3:
        return False
    q = quote.strip()
    if q in corpus:
        return True
    norm_q = " ".join(q.split())
    if norm_q in corpus:
        return True
    escaped_q = json.dumps(q)[1:-1]
    if escaped_q in corpus:
        return True
    norm_escaped = " ".join(escaped_q.split())
    return norm_escaped in corpus


def build_candidate_record_from_session_card(
    card: SessionCardData,
    source_ref: str,
    privacy_tier: PrivacyTier = "internal",
) -> CandidateRecord:
    """Build a validated CandidateRecord from SessionCardData with anti-hallucination evidence."""
    evidence_list: list[CandidateEvidence] = []

    # 1. Assistant resolution evidence anchor (primary outcome verification)
    if card.assistant_quote and _is_quote_in_corpus(card.assistant_quote, card.raw_corpus):
        evidence_list.append(CandidateEvidence(
            locator_type="assistant_resolution",
            locator_value=f"session:{card.session_id}#resolution",
            exact_quote=card.assistant_quote,
        ))

    # 2. User voice evidence anchor (user intent verification)
    if card.user_quote and _is_quote_in_corpus(card.user_quote, card.raw_corpus):
        evidence_list.append(CandidateEvidence(
            locator_type="user_prompt",
            locator_value=f"session:{card.session_id}#initial_goal",
            exact_quote=card.user_quote,
        ))

    rec_id = f"session:{card.source_id}:{card.session_id}"
    entities = [
        f"project:{card.project}",
        f"category:{card.sub_category}",
        f"source:{card.source_id}",
    ]
    for tool in card.tools_used[:4]:
        entities.append(f"tool:{tool}")

    return CandidateRecord(
        record_id=rec_id,
        version_id="v1",
        source_id=card.source_id,
        category=card.category,
        project=card.project,
        title=card.title,
        summary=card.summary,
        full_content=card.full_content,
        original_status="captured",
        original_ref=f"{source_ref}#{card.session_id}",
        assertion_status="confirmed",
        privacy_tier=privacy_tier,
        readers=["librarian", "orchestrator"],
        evidence=evidence_list,
        entities=entities,
    )


def parse_codex_sqlite_thread_data(
    sqlite_path: Path | str,
    limit: int | None = None,
) -> list[SessionCardData]:
    """Parse Codex thread_history_1.sqlite directly into coherent session card data."""
    path = Path(sqlite_path)
    if not path.is_file():
        return []

    uri = f"file:{path.resolve().as_posix()}?mode=ro"
    cards: list[SessionCardData] = []

    try:
        conn = sqlite3.connect(uri, uri=True)
    except sqlite3.Error:
        conn = sqlite3.connect(str(path))

    try:
        cur = conn.cursor()
        query = """
        SELECT thread_id, count(turn_id) as turns, min(started_at), max(completed_at)
        FROM thread_turns
        GROUP BY thread_id
        ORDER BY max(started_at) DESC
        """
        if limit is not None and limit > 0:
            query += f" LIMIT {int(limit)}"

        cur.execute(query)
        thread_rows = cur.fetchall()

        for tid, _, start_ts, end_ts in thread_rows:
            cur.execute("""
            SELECT item_type, item_json
            FROM thread_items
            WHERE thread_id = ? AND item_type IN (
                'userMessage', 'agentMessage', 'commandExecution', 'mcpToolCall'
            )
            ORDER BY created_at_ms ASC
            """, (tid,))

            user_prompts: list[str] = []
            assistant_texts: list[str] = []
            tools_used: set[str] = set()
            touched_files: set[str] = set()
            first_raw_user_line = ""
            last_raw_assistant_line = ""

            for itype, ijson in cur.fetchall():
                try:
                    d = json.loads(ijson)
                except json.JSONDecodeError:
                    continue

                if itype == "userMessage":
                    c_list = d.get("content", [])
                    txt = ""
                    if isinstance(c_list, list):
                        txt = "\n".join(
                            x.get("text", "") for x in c_list if isinstance(x, dict) and "text" in x
                        )
                    elif isinstance(c_list, str):
                        txt = c_list

                    cleaned = clean_user_text(txt)
                    if (
                        cleaned
                        and _is_genuine_codex_user_text(cleaned)
                        and cleaned not in user_prompts
                    ):
                        user_prompts.append(cleaned)
                        if not first_raw_user_line:
                            lines = [l.strip() for l in cleaned.splitlines() if len(l.strip()) >= 5]
                            first_raw_user_line = lines[0] if lines else cleaned[:80]

                elif itype == "agentMessage":
                    txt = d.get("text", "")
                    if txt:
                        assistant_texts.append(txt)
                        lines = [
                            l.strip() for l in txt.splitlines()
                            if len(l.strip()) >= 8 and not l.strip().startswith(("#", "```"))
                        ]
                        if lines:
                            last_raw_assistant_line = lines[-1]

                elif itype in ("commandExecution", "mcpToolCall"):
                    tname = d.get("command") or d.get("name") or itype
                    tools_used.add(str(tname).split()[0])
                    for fpath in extract_paths_from_text(ijson):
                        touched_files.add(fpath)

            if not user_prompts:
                continue

            first_prompt_lines = [l.strip() for l in user_prompts[0].splitlines() if l.strip()]
            initial_goal = first_prompt_lines[0] if first_prompt_lines else "Codex Task"
            if len(initial_goal) > 120:
                initial_goal = initial_goal[:117] + "..."

            resolution_snippet = "Completed."
            if assistant_texts:
                candidate_lines = [
                    l.strip() for l in assistant_texts[-1].splitlines()
                    if l.strip() and not l.strip().startswith("#")
                ]
                if candidate_lines:
                    resolution_snippet = "\n".join(candidate_lines[:4])
                    if len(resolution_snippet) > 400:
                        resolution_snippet = resolution_snippet[:397] + "..."

            all_paths = sorted(touched_files)
            project = detect_project(all_paths, " ".join(user_prompts))
            category, sub_cat = classify_session_category(user_prompts, assistant_texts)

            title = f"[{project}] {sub_cat}: {initial_goal}"
            summary = f"User: {initial_goal} -> Outcome: {resolution_snippet.splitlines()[0]}"
            if len(summary) > 240:
                summary = summary[:237] + "..."

            prompts_md = "\n".join(f"{i+1}. {p}" for i, p in enumerate(user_prompts[:6]))
            if len(user_prompts) > 6:
                prompts_md += f"\n*(+ {len(user_prompts) - 6} additional turns)*"

            files_md = (
                "\n".join(f"- `{f}`" for f in all_paths[:8])
                if all_paths
                else "- *(None recorded)*"
            )
            tools_str = ", ".join(f"`{t}`" for t in sorted(tools_used)) if tools_used else "None"

            first_time = str(start_ts or "")
            last_time = str(end_ts or "")

            full_content = (
                f"### 用户诉求 (User Voice)\n"
                f"- **核心目标**: {initial_goal}\n"
                f"- **关键指令与历程**:\n{prompts_md}\n\n"
                f"### 解决结果与产出 (Resolution & Outcomes)\n"
                f"- **结论与方案**:\n{resolution_snippet}\n"
                f"- **涉及项目**: {project}\n"
                f"- **会话分类**: {sub_cat} ({category})\n"
                f"- **关键路径/文件**:\n{files_md}\n"
                f"- **调用工具**: {tools_str}\n\n"
                f"### 会话元信息 (Session Info)\n"
                f"- **会话标识**: `codex:thread:{tid}`\n"
                f"- **时间范围**: {first_time or 'N/A'} ~ {last_time or 'N/A'}\n"
                f"- **用户交互**: 共 {len(user_prompts)} 轮明确输入\n"
            )

            user_quote = first_raw_user_line or initial_goal
            assistant_quote = last_raw_assistant_line or resolution_snippet.splitlines()[0]
            raw_corpus = "\n".join(user_prompts + assistant_texts)

            cards.append(SessionCardData(
                session_id=str(tid),
                source_id="codex-threads",
                project=project,
                category=category,
                sub_category=sub_cat,
                title=title,
                summary=summary,
                full_content=full_content,
                initial_goal=initial_goal,
                user_prompts=user_prompts,
                resolution_snippet=resolution_snippet,
                tools_used=sorted(tools_used),
                touched_files=all_paths,
                started_at=first_time,
                ended_at=last_time,
                user_quote=user_quote,
                assistant_quote=assistant_quote,
                raw_corpus=raw_corpus,
            ))
    finally:
        conn.close()

    return cards


def extract_codex_sqlite_records(
    sqlite_path: Path | str,
    source_ref: str = "",
    limit: int | None = None,
    privacy_tier: PrivacyTier = "internal",
) -> list[CandidateRecord]:
    """Extract CandidateRecords directly from Codex thread_history_1.sqlite."""
    ref = source_ref or str(sqlite_path)
    cards = parse_codex_sqlite_thread_data(sqlite_path, limit=limit)
    return [
        build_candidate_record_from_session_card(c, source_ref=ref, privacy_tier=privacy_tier)
        for c in cards
    ]
